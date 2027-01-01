"""Nenhum teste usa a rede: um servidor de mentira, neste computador, faz o papel dos serviços."""

import json
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from laboratorio.modelos import (Claude, ErroDoModelo, Gravadas, Ollama, OpenAI, Resposta, chave, custo, envia,
                                 grava)

SEGREDO = "chave-de-mentira-123"
DO_OLLAMA = {"model": "qwen3.5:4b", "message": {"role": "assistant", "content": " Que lance! "},
             "prompt_eval_count": 40, "eval_count": 7, "done_reason": "stop"}
DO_CLAUDE = {"model": "claude-haiku-5-5", "stop_reason": "end_turn", "usage": {"input_tokens": 40, "output_tokens": 7},
             "content": [{"type": "thinking", "thinking": ""}, {"type": "text", "text": "Que "},
                         {"type": "text", "text": "lance! "}]}
DA_OPENAI = {"model": "gpt-6-luna", "usage": {"prompt_tokens": 40, "completion_tokens": 7},
             "choices": [{"finish_reason": "stop", "message": {"role": "assistant", "content": " Que lance!"}}]}


class DeMentira(HTTPServer):
    codigo, corpo, demora = 200, b"{}", 0

    def responde(self, corpo, codigo=200):
        self.codigo, self.corpo = codigo, corpo if isinstance(corpo, bytes) else json.dumps(corpo).encode()

    @property
    def endereco(self):
        return f"http://127.0.0.1:{self.server_port}"


class Atende(BaseHTTPRequestHandler):
    def do_POST(self):
        corpo = self.rfile.read(int(self.headers["Content-Length"]))
        self.server.pedidos.append((self.path, self.headers, json.loads(corpo)))
        time.sleep(self.server.demora)
        try:
            self.send_response(self.server.codigo)
            self.end_headers()
            self.wfile.write(self.server.corpo)
        except OSError:
            pass                                    # quem perguntou já desistiu

    def log_message(self, *_):
        pass


@pytest.fixture
def servidor(monkeypatch):
    for nome in ("http_proxy", "HTTP_PROXY", "OLLAMA_MODEL", "OLLAMA_HOST"):
        monkeypatch.delenv(nome, raising=False)
    monkeypatch.setenv("ANTHROPIC_API_KEY", SEGREDO)
    monkeypatch.setenv("OPENAI_API_KEY", SEGREDO)
    s = DeMentira(("127.0.0.1", 0), Atende)
    s.pedidos = []
    threading.Thread(target=s.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True).start()
    yield s
    s.shutdown()
    s.server_close()


# ---- o que vai e o que volta

def test_ollama(servidor):
    servidor.responde(DO_OLLAMA)
    r = Ollama(endereco=servidor.endereco + "/").responde("Narre.", "23-18")
    assert r == Resposta("Que lance!", "qwen3.5:4b", 40, 7, False)
    caminho, cabecalhos, corpo = servidor.pedidos[0]
    assert caminho == "/api/chat"
    assert cabecalhos["Content-Type"] == "application/json"
    assert corpo["model"] == "qwen3.5:4b" and corpo["stream"] is False and corpo["think"] is False
    assert corpo["messages"] == [{"role": "system", "content": "Narre."}, {"role": "user", "content": "23-18"}]
    assert corpo["options"] == {"temperature": 0, "seed": 2026, "num_predict": 300}


def test_ollama_nao_passa_por_proxy_nem_leva_chave(servidor, monkeypatch):
    monkeypatch.setenv("http_proxy", "http://127.0.0.1:9")
    monkeypatch.setenv("no_proxy", "")
    monkeypatch.setattr("urllib.request._opener", None)     # sem isto, valeria o proxy lido no primeiro pedido
    servidor.responde(DO_OLLAMA)
    assert Ollama(endereco=servidor.endereco).responde("a", "b").texto == "Que lance!"
    assert SEGREDO not in str(servidor.pedidos[0][1])


def test_ollama_le_o_modelo_e_o_endereco_do_ambiente(monkeypatch):
    monkeypatch.setenv("OLLAMA_MODEL", "outro:1b")
    monkeypatch.setenv("OLLAMA_HOST", "http://127.0.0.1:9/")
    assert (Ollama().modelo, Ollama().endereco) == ("outro:1b", "http://127.0.0.1:9")
    assert Ollama("este:2b").modelo == "este:2b"


def test_claude(servidor):
    servidor.responde(DO_CLAUDE)
    r = Claude(endereco=servidor.endereco).responde("Narre.", "23-18")
    assert r == Resposta("Que lance!", "claude-haiku-5-5", 40, 7, False)
    caminho, cabecalhos, corpo = servidor.pedidos[0]
    assert caminho == "/v1/messages"
    assert cabecalhos["x-api-key"] == SEGREDO and cabecalhos["anthropic-version"] == "2026-10-21"
    assert corpo == {"model": "claude-haiku-5-5", "max_tokens": 300, "thinking": {"type": "disabled"},
                     "system": "Narre.", "messages": [{"role": "user", "content": "23-18"}]}


def test_openai(servidor):
    servidor.responde(DA_OPENAI)
    r = OpenAI(endereco=servidor.endereco + "/v1").responde("Narre.", "23-18")
    assert r == Resposta("Que lance!", "gpt-6-luna", 40, 7, False)
    caminho, cabecalhos, corpo = servidor.pedidos[0]
    assert caminho == "/v1/chat/completions"
    assert cabecalhos["Authorization"] == f"Bearer {SEGREDO}"
    assert corpo["model"] == "gpt-6-luna" and corpo["max_completion_tokens"] == 300
    assert corpo["reasoning_effort"] == "none"
    assert corpo["messages"] == [{"role": "system", "content": "Narre."}, {"role": "user", "content": "23-18"}]


def test_outro_servico_no_mesmo_formato(servidor, monkeypatch):
    monkeypatch.setenv("OUTRA_CHAVE", "outra-de-mentira")
    servidor.responde({**DA_OPENAI, "model": "outro"})
    r = OpenAI("outro", servidor.endereco, "OUTRA_CHAVE").responde("a", "b")
    assert r.modelo == "outro"
    assert servidor.pedidos[0][1]["Authorization"] == "Bearer outra-de-mentira"


@pytest.mark.parametrize("classe, corpo", [
    (Ollama, {**DO_OLLAMA, "done_reason": "length"}),
    (Claude, {**DO_CLAUDE, "stop_reason": "max_tokens"}),
    (OpenAI, {**DA_OPENAI, "choices": [{**DA_OPENAI["choices"][0], "finish_reason": "length"}]}),
])
def test_resposta_cortada(servidor, classe, corpo):
    servidor.responde(corpo)
    assert classe(endereco=servidor.endereco).responde("a", "b").cortada is True


# ---- o que dá errado

@pytest.mark.parametrize("codigo, frase", [(400, "recusado"), (401, "chave"), (404, "modelo"), (429, "crédito"),
                                           (500, "falhou"), (529, "falhou")])
def test_cada_codigo_vira_uma_frase_sem_a_chave(servidor, codigo, frase):
    servidor.responde({"error": SEGREDO}, codigo)
    with pytest.raises(ErroDoModelo) as erro:
        Claude(endereco=servidor.endereco).responde("a", "b")
    assert frase in str(erro.value) and str(codigo) in str(erro.value)
    assert SEGREDO not in str(erro.value)
    assert erro.value.__suppress_context__
    assert erro.value.codigo == codigo


def test_ninguem_atende():
    with pytest.raises(ErroDoModelo, match="está ligado") as erro:
        Ollama(endereco="http://127.0.0.1:9").responde("a", "b")
    assert erro.value.codigo is None


def test_demora_demais(servidor):
    servidor.demora = 0.5
    with pytest.raises(ErroDoModelo, match="0.1 segundos"):
        Ollama(endereco=servidor.endereco, espera=0.1).responde("a", "b")


def test_resposta_que_nao_e_json(servidor):
    servidor.responde(b"<html>manutencao</html>")
    with pytest.raises(ErroDoModelo, match="JSON"):
        envia(servidor.endereco, {}, {}, 5)


def test_o_modelo_se_recusa(servidor):
    servidor.responde({**DO_CLAUDE, "stop_reason": "refusal", "content": []})
    with pytest.raises(ErroDoModelo, match="recusou"):
        Claude(endereco=servidor.endereco).responde("a", "b")


def test_openai_sem_texto(servidor):
    servidor.responde({**DA_OPENAI, "choices": [{"finish_reason": "stop", "message": {"content": None}}]})
    with pytest.raises(ErroDoModelo, match="texto"):
        OpenAI(endereco=servidor.endereco).responde("a", "b")


@pytest.mark.parametrize("valor", [None, "", "  \n"])
def test_sem_chave_nada_sai_do_computador(servidor, monkeypatch, valor):
    monkeypatch.delenv("ANTHROPIC_API_KEY")
    if valor is not None:
        monkeypatch.setenv("ANTHROPIC_API_KEY", valor)
    with pytest.raises(ErroDoModelo, match="defina ANTHROPIC_API_KEY"):
        Claude(endereco=servidor.endereco).responde("a", "b")
    assert servidor.pedidos == []


def test_a_chave_perde_a_quebra_de_linha(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", SEGREDO + "\n")
    assert chave("ANTHROPIC_API_KEY") == SEGREDO


# ---- o custo e as gravações

def test_custo():
    assert custo(Resposta("", "claude-haiku-5-5", 1_000_000, 0)) == pytest.approx(0.10)
    assert custo(Resposta("", "gpt-6-luna", 0, 1_000_000)) == pytest.approx(0.50)
    assert custo(Resposta("", "qwen3.5:4b", 10, 10)) is None


def test_grava_e_toca_de_novo(tmp_path):
    fita, r = tmp_path / "fitas.json", Resposta("Olé, ação!", "m1", 3, 4, True)
    grava(fita, "Narre.", "A", r, data="2027-01-01")
    grava(fita, "Narre.", "A", Resposta("outra", "m2", 1, 1))
    assert Gravadas(fita).responde("Narre.", "A") == r
    assert Gravadas(fita, "m2").responde("Narre.", "A").texto == "outra"
    assert json.loads(fita.read_text(encoding="utf-8"))[0]["data"] == "2027-01-01"
    assert "ação" in fita.read_text(encoding="utf-8")


@pytest.mark.parametrize("instrucao, pedido", [("Narre.", "B"), ("Cante.", "A")])
def test_pedido_que_ninguem_gravou(tmp_path, instrucao, pedido):
    grava(tmp_path / "f.json", "Narre.", "A", Resposta("x", "m", 1, 1))
    with pytest.raises(ErroDoModelo, match="não há gravação"):
        Gravadas(tmp_path / "f.json").responde(instrucao, pedido)
