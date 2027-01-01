"""Aula 24: falar com um modelo de linguagem. Quatro lugares diferentes, uma porta só.

    modelo = Ollama()                                   # no seu computador, sem chave
    modelo = Claude()                                   # serviço pago, com ANTHROPIC_API_KEY
    modelo = OpenAI()                                   # serviço pago, com OPENAI_API_KEY
    modelo = Gravadas()                                 # respostas guardadas, sem rede nenhuma
    modelo.responde("Você é comentarista.", "Narre: ...").texto

Só a biblioteca padrão. As chaves vêm do ambiente, e nunca aparecem nas mensagens de erro.
"""

import json
import os
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass
from pathlib import Path

GRAVACOES = Path(__file__).parent / "narracoes.json"
TAMANHO = 300                                       # o máximo de tokens de uma resposta
# dólares por milhão de tokens, na ida e na volta; lidos nas páginas dos serviços em 01/01/2027
PRECOS = {"claude-haiku-5-5": (0.10, 0.50), "gpt-6-luna": (0.10, 0.50)}


class ErroDoModelo(RuntimeError):
    """O modelo não respondeu. A mensagem diz por quê, e `codigo` é o do HTTP, quando houve um."""

    def __init__(self, frase: str, codigo: int = None):
        super().__init__(frase)
        self.codigo = codigo


@dataclass(frozen=True)
class Resposta:
    texto: str
    modelo: str
    entrada: int                                    # tokens que foram
    saida: int                                      # tokens que voltaram
    cortada: bool = False                           # bateu no máximo antes de terminar


def custo(resposta: Resposta):
    """Quanto a resposta custou, em dólares. None se o preço do modelo não está na tabela."""
    if resposta.modelo not in PRECOS:
        return None
    ida, volta = PRECOS[resposta.modelo]
    return (resposta.entrada * ida + resposta.saida * volta) / 1_000_000


def chave(nome: str) -> str:
    """A chave, que mora no ambiente. Não a escreva no programa, nem a imprima."""
    valor = os.environ.get(nome, "").strip()
    if not valor:
        raise ErroDoModelo(f"falta a chave: defina {nome} no ambiente")
    return valor


def envia(endereco: str, pedido: dict, cabecalhos: dict, espera: float, abre=urllib.request.urlopen) -> dict:
    """Um POST com JSON na ida e na volta. Toda falha vira ErroDoModelo, com uma frase que se entende."""
    corpo = json.dumps(pedido).encode("utf-8")
    requisicao = urllib.request.Request(endereco, corpo, {"Content-Type": "application/json", **cabecalhos})
    try:
        with abre(requisicao, timeout=espera) as resposta:
            return json.loads(resposta.read())
    except urllib.error.HTTPError as erro:
        motivos = {401: "a chave não foi aceita", 404: "não há esse modelo ou esse endereço",
                   429: "pedidos demais, ou acabou o crédito"}
        motivo = motivos.get(erro.code, "o serviço falhou" if erro.code >= 500 else "o pedido foi recusado")
        raise ErroDoModelo(f"{motivo} (código {erro.code})", erro.code) from None
    except TimeoutError:
        raise ErroDoModelo(f"sem resposta em {espera:g} segundos") from None
    except urllib.error.URLError as erro:
        if isinstance(erro.reason, TimeoutError):
            raise ErroDoModelo(f"sem resposta em {espera:g} segundos") from None
        raise ErroDoModelo("ninguém atendeu nesse endereço: o serviço está ligado?") from None
    except ValueError:
        raise ErroDoModelo("a resposta não veio em JSON") from None


class Ollama:
    """Um modelo no próprio computador, pelo programa Ollama."""

    def __init__(self, modelo: str = None, endereco: str = None, espera: float = 240, semente: int = 2026):
        self.modelo = modelo or os.environ.get("OLLAMA_MODEL", "qwen3.5:4b")
        self.endereco = (endereco or os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434")).rstrip("/")
        self.espera, self.semente = espera, semente

    def responde(self, instrucao: str, pedido: str) -> Resposta:
        corpo = {"model": self.modelo, "stream": False, "think": False,
                 "messages": [{"role": "system", "content": instrucao}, {"role": "user", "content": pedido}],
                 "options": {"temperature": 0, "seed": self.semente, "num_predict": TAMANHO}}
        sem_proxy = urllib.request.build_opener(urllib.request.ProxyHandler({})).open
        r = envia(f"{self.endereco}/api/chat", corpo, {}, self.espera, sem_proxy)
        return Resposta(r["message"]["content"].strip(), r["model"], r.get("prompt_eval_count", 0),
                        r.get("eval_count", 0), r.get("done_reason") == "length")


class Claude:
    """O serviço da Anthropic. Pago, por token."""

    def __init__(self, modelo: str = "claude-haiku-5-5", endereco: str = "https://api.anthropic.com",
                 espera: float = 60):
        self.modelo, self.endereco, self.espera = modelo, endereco, espera

    def responde(self, instrucao: str, pedido: str) -> Resposta:
        corpo = {"model": self.modelo, "max_tokens": TAMANHO, "thinking": {"type": "disabled"},
                 "system": instrucao, "messages": [{"role": "user", "content": pedido}]}
        cabecalhos = {"x-api-key": chave("ANTHROPIC_API_KEY"), "anthropic-version": "2026-10-21"}
        r = envia(f"{self.endereco}/v1/messages", corpo, cabecalhos, self.espera)
        if r.get("stop_reason") == "refusal":
            raise ErroDoModelo("o modelo se recusou a responder")
        texto = "".join(bloco["text"] for bloco in r["content"] if bloco["type"] == "text")
        return Resposta(texto.strip(), r["model"], r["usage"]["input_tokens"], r["usage"]["output_tokens"],
                        r["stop_reason"] == "max_tokens")


class OpenAI:
    """O serviço da OpenAI. Vários outros aceitam o mesmo formato: troque o endereço, o modelo e a chave."""

    def __init__(self, modelo: str = "gpt-6-luna", endereco: str = "https://api.openai.com/v1",
                 nome_da_chave: str = "OPENAI_API_KEY", espera: float = 60):
        self.modelo, self.endereco = modelo, endereco
        self.nome_da_chave, self.espera = nome_da_chave, espera

    def responde(self, instrucao: str, pedido: str) -> Resposta:
        corpo = {"model": self.modelo, "max_completion_tokens": TAMANHO, "reasoning_effort": "none",
                 "messages": [{"role": "system", "content": instrucao}, {"role": "user", "content": pedido}]}
        cabecalhos = {"Authorization": f"Bearer {chave(self.nome_da_chave)}"}
        r = envia(f"{self.endereco}/chat/completions", corpo, cabecalhos, self.espera)
        escolha = r["choices"][0]
        if not escolha["message"].get("content"):
            raise ErroDoModelo("o modelo não devolveu texto")
        return Resposta(escolha["message"]["content"].strip(), r["model"], r["usage"]["prompt_tokens"],
                        r["usage"]["completion_tokens"], escolha["finish_reason"] == "length")


class Gravadas:
    """Respostas que um modelo já deu, guardadas com o pedido. Serve sem rede, e sempre diz a mesma coisa."""

    def __init__(self, arquivo=GRAVACOES, modelo: str = None):
        fitas = json.loads(Path(arquivo).read_text(encoding="utf-8"))
        self.fitas = [f for f in fitas if modelo is None or f["modelo"] == modelo]

    def responde(self, instrucao: str, pedido: str) -> Resposta:
        for fita in self.fitas:
            if (fita["instrucao"], fita["pedido"]) == (instrucao, pedido):
                return Resposta(**{campo: fita[campo] for campo in Resposta.__dataclass_fields__})
        raise ErroDoModelo("não há gravação para este pedido: use um modelo de verdade")


def grava(arquivo, instrucao: str, pedido: str, resposta: Resposta, **ficha) -> None:
    """Acrescenta uma gravação. Na ficha vão a data, a versão e os parâmetros. Grave o que veio, sem corrigir."""
    arquivo = Path(arquivo)
    fitas = json.loads(arquivo.read_text(encoding="utf-8")) if arquivo.exists() else []
    fitas.append({"instrucao": instrucao, "pedido": pedido, **asdict(resposta), **ficha})
    arquivo.write_text(json.dumps(fitas, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
