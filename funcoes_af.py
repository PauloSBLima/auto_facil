"""
👓 1.0 Sobre

Projeto: Agente de IA para Agendamento de Serviços em Oficinas Automotivas 🚗
Nome do Projeto: auto_facil
Autoria: Paulo Sérgio Barreiros Lima

Módulo central de constantes, funções auxiliares, persistência, ferramentas e rotinas de atendimento.
"""

from datetime import (
    datetime,  # Para obter a data e hora atual.
    timedelta,  # Para manipular datas, como calcular o próximo dia útil.
)
import hashlib  # Para verificação segura via hash criptográfico PBKDF2-HMAC-SHA256.
import hmac  # Para comparação em tempo constante dos digests.
import json  # Para manipular dados em formato JSON, especialmente ao interagir com a LLM.
import os  # Para operações de sistema, como verificar a existência de arquivos.
import re  # Para expressões regulares, útil na validação e normalização de entradas como placas de veículos.
import unicodedata  # Para normalizar strings, especialmente ao lidar com acentos e caracteres especiais em entradas de usuários.
import holidays  # Biblioteca oficial de feriados nacionais e estaduais.
import ollama  # Biblioteca para interagir com o modelo de linguagem Ollama, permitindo chamadas de chat e execução de ferramentas.

# =========================================================================
# SEGURANÇA — HASH CRIPTOGRÁFICO DA SENHA MASTER (PBKDF2-HMAC-SHA256)
# =========================================================================
SENHA_MASTER_SALT_HEX = "6175746f5f666163696c5f73616c745f32303236"
SENHA_MASTER_HASH_HEX = (
    "a7930812af830bd2dbc38c9a5800c306ca83369abea4220681de6f76223857cd"
)
SENHA_MASTER_ITERACOES = 120_000


def verificar_senha_master(senha_informada: str | None) -> bool:
  """Valida a senha master contra o hash PBKDF2-HMAC-SHA256 armazenado."""
  if not senha_informada:
    return False
  salt = bytes.fromhex(SENHA_MASTER_SALT_HEX)
  esperado = bytes.fromhex(SENHA_MASTER_HASH_HEX)
  calculado = hashlib.pbkdf2_hmac(
      "sha256",
      str(senha_informada).encode("utf-8"),
      salt,
      SENHA_MASTER_ITERACOES,
  )
  return hmac.compare_digest(calculado, esperado)


# =========================================================================
# CONSTANTES DE ARQUIVOS, MODELO E CALENDÁRIO / UNIDADES REGIONAIS
# =========================================================================
ARQUIVO_AGENDAMENTOS = "agendamentos.txt"
ARQUIVO_AGENDAMENTOS_PREFIXO = "agendamentos"
ARQUIVO_FORNECEDORES_PREFIXO = "Fornecedores"
ARQUIVO_CONVERSA = "conversa.txt"
MODELO_IA = "qwen2.5:1.5b"
ESTADO_OFICINA = "SC"  # Define feriados (UF), unidade física e arquivos por UF
SERVICO_AVALIACAO_PRESENCIAL = "Serviço a ser avaliado presencialmente"
LIMITE_TENTATIVAS = 3

ENDERECOS_OFICINA: dict[str, dict[str, str]] = {
    "SC": {
        "unidade": "Unidade Santa Catarina — Florianópolis",
        "endereco": (
            "Av. Beira-Mar Norte, 1450 — Centro, Florianópolis - SC, CEP"
            " 88015-200"
        ),
        "WhatsApp": "(48) 99123-8888",
    },
    "SP": {
        "unidade": "Unidade São Paulo — Capital",
        "endereco": (
            "Av. Cruzeiro do Sul, 2280 — Santana, São Paulo - SP, CEP"
            " 02030-100"
        ),
        "WhatsApp": "(11) 99234-8888",
    },
    "RJ": {
        "unidade": "Unidade Rio de Janeiro — Capital",
        "endereco": (
            "Rua Barão de São Félix, 185 — Saúde, Rio de Janeiro - RJ, CEP"
            " 20085-040"
        ),
        "WhatsApp": "(21) 99345-8888",
    },
    "MG": {
        "unidade": "Unidade Minas Gerais — Belo Horizonte",
        "endereco": (
            "Av. Antônio Carlos, 4120 — São Luiz, Belo Horizonte - MG, CEP"
            " 31270-010"
        ),
        "WhatsApp": "(31) 99456-8888",
    },
    "PR": {
        "unidade": "Unidade Paraná — Curitiba",
        "endereco": (
            "Av. Presidente Kennedy, 1950 — Água Verde, Curitiba - PR, CEP"
            " 80610-010"
        ),
        "WhatsApp": "(41) 99567-8888",
    },
    "RS": {
        "unidade": "Unidade Rio Grande do Sul — Porto Alegre",
        "endereco": (
            "Av. Sertório, 3890 — Jardim Lindóia, Porto Alegre - RS, CEP"
            " 91050-001"
        ),
        "WhatsApp": "(51) 99678-8888",
    },
}

ENDERECO_PADRAO_OFICINA = (
    "Unidade Matriz Auto Fácil — Av. Beira-Mar Norte, 1450 — Centro,"
    " Florianópolis - SC, CEP 88015-200"
)
WHATSAPP_PADRAO_OFICINA = "(48) 99123-8888"

# =========================================================================
# CORES ANSI PARA TERMINAL (TEMA DARK)
# =========================================================================
NEGRITO = "\033[1m"
AMARELO = "\033[93m"
VERDE = "\033[92m"
VERMELHO = "\033[91m"
AZUL = "\033[94m"
RESET = "\033[0m"

# =========================================================================
# TABELA ÚNICA DE SERVIÇOS E GRADE PADRÃO DA OFICINA (TODAS AS LOJAS)
# =========================================================================
TABELA_PRECOS = {
    "alinhamento": {"preco": 100.00, "tempo": "30 min"},
    "alinhamento de direção": {"preco": 110.00, "tempo": "35 min"},
    "alternador": {"preco": 480.00, "tempo": "1h30"},
    "amortecedores": {"preco": 650.00, "tempo": "2h"},
    "ar condicionado": {"preco": 180.00, "tempo": "1h"},
    "balanceamento": {"preco": 90.00, "tempo": "30 min"},
    "bateria": {"preco": 450.00, "tempo": "30 min"},
    "bomba d'água": {"preco": 340.00, "tempo": "2h"},
    "bomba de combustível": {"preco": 420.00, "tempo": "1h30"},
    "buchas de suspensão": {"preco": 280.00, "tempo": "1h30"},
    "cambagem": {"preco": 120.00, "tempo": "40 min"},
    "catalisador": {"preco": 790.00, "tempo": "1h30"},
    "coifa da homocinética": {"preco": 190.00, "tempo": "1h"},
    "correia dentada": {"preco": 520.00, "tempo": "2h30"},
    "correia do alternador": {"preco": 140.00, "tempo": "40 min"},
    "diagnóstico eletrônico": {"preco": 130.00, "tempo": "45 min"},
    "disco de freio": {"preco": 360.00, "tempo": "1h30"},
    "embreagem": {"preco": 850.00, "tempo": "4h"},
    "escapamento": {"preco": 290.00, "tempo": "1h"},
    "filtro de ar": {"preco": 75.00, "tempo": "20 min"},
    "filtro de ar condicionado": {"preco": 85.00, "tempo": "20 min"},
    "filtro de combustível": {"preco": 80.00, "tempo": "25 min"},
    "filtro de óleo": {"preco": 70.00, "tempo": "20 min"},
    "fluido de arrefecimento": {"preco": 140.00, "tempo": "40 min"},
    "fluido de direção hidráulica": {"preco": 130.00, "tempo": "40 min"},
    "fluido de freio": {"preco": 120.00, "tempo": "40 min"},
    "freios": {"preco": 240.00, "tempo": "1h"},
    "higienização do ar condicionado": {"preco": 110.00, "tempo": "30 min"},
    "injeção eletrônica": {"preco": 220.00, "tempo": "1h"},
    "junta do cabeçote": {"preco": 1200.00, "tempo": "6h"},
    "junta homocinética": {"preco": 390.00, "tempo": "1h30"},
    "limpeza de bicos injetores": {"preco": 210.00, "tempo": "1h"},
    "limpeza do sistema de arrefecimento": {"preco": 160.00, "tempo": "50 min"},
    "motor de partida": {"preco": 460.00, "tempo": "1h30"},
    "óleo do câmbio": {"preco": 230.00, "tempo": "50 min"},
    "pastilha de freio": {"preco": 210.00, "tempo": "50 min"},
    "pivô de suspensão": {"preco": 170.00, "tempo": "1h"},
    "radiador": {"preco": 580.00, "tempo": "2h"},
    "regulagem de faróis": {"preco": 60.00, "tempo": "20 min"},
    "revisão": {"preco": 320.00, "tempo": "1h30"},
    "rodízio de pneus": {"preco": 80.00, "tempo": "30 min"},
    "rolamento de roda": {"preco": 260.00, "tempo": "1h15"},
    "sangria de freio": {"preco": 110.00, "tempo": "40 min"},
    "scanner automotivo": {"preco": 120.00, "tempo": "30 min"},
    "sensor de oxigênio": {"preco": 270.00, "tempo": "45 min"},
    "terminal de direção": {"preco": 180.00, "tempo": "50 min"},
    "troca de óleo": {"preco": 150.00, "tempo": "40 min"},
    "troca de pneus": {"preco": 120.00, "tempo": "40 min"},
    "válvula termostática": {"preco": 220.00, "tempo": "1h"},
    "velas de ignição": {"preco": 190.00, "tempo": "40 min"},
}

GRADE_HORARIOS_PADRAO = [
    "08:00",
    "09:00",
    "10:00",
    "11:00",
    "12:00",
    "13:00",
    "14:00",
    "15:00",
    "16:00",
    "17:00",
]

HORA_ENCERRAMENTO_EXPEDIENTE = 18  # 18:00

DIAS_SEMANA_PT = {
    0: "segunda-feira",
    1: "terça-feira",
    2: "quarta-feira",
    3: "quinta-feira",
    4: "sexta-feira",
    5: "sábado",
    6: "domingo",
}

WEEKDAY_ALIAS_MAP = {
    "segunda": 0,
    "segunda-feira": 0,
    "segunda feira": 0,
    "terca": 1,
    "terca-feira": 1,
    "terca feira": 1,
    "quarta": 2,
    "quarta-feira": 2,
    "quarta feira": 2,
    "quinta": 3,
    "quinta-feira": 3,
    "quinta feira": 3,
    "sexta": 4,
    "sexta-feira": 4,
    "sexta feira": 4,
    "sabado": 5,
    "domingo": 6,
}

MESES_PT = {
    "jan": 1,
    "janeiro": 1,
    "fev": 2,
    "fevereiro": 2,
    "mar": 3,
    "marco": 3,
    "abr": 4,
    "abril": 4,
    "mai": 5,
    "maio": 5,
    "jun": 6,
    "junho": 6,
    "jul": 7,
    "julho": 7,
    "ago": 8,
    "agosto": 8,
    "set": 9,
    "setembro": 9,
    "out": 10,
    "outubro": 10,
    "nov": 11,
    "novembro": 11,
    "dez": 12,
    "dezembro": 12,
}

STOPWORDS_SERVICO = {
    "a",
    "o",
    "as",
    "os",
    "de",
    "do",
    "da",
    "dos",
    "das",
    "e",
    "em",
    "no",
    "na",
    "nos",
    "nas",
    "para",
    "por",
    "com",
    "um",
    "uma",
    "servico",
    "serviço",
    "valor",
    "preco",
    "preço",
    "orcamento",
    "orçamento",
    "quero",
    "fazer",
    "agendar",
    "marcar",
    "preciso",
    "gostaria",
    "tem",
    "ha",
    "há",
    "hoje",
    "amanha",
    "amanhã",
    "dia",
    "hora",
    "horas",
    "horario",
    "horário",
    "horarios",
    "horários",
    "disponivel",
    "disponível",
    "avaliacao",
    "avaliação",
    "analise",
    "análise",
    "oficina",
    "carro",
    "veiculo",
    "veículo",
}

_CACHE_FERIADOS_BR: dict[tuple[int, str | None], holidays.HolidayBase] = {}


# =========================================================================
# FUNÇÕES AUXILIARES DE TEXTO, DATA, FERIADOS, UNIDADE E SERVIÇOS
# =========================================================================
def formatar_moeda_br(valor: float | int) -> str:
  numero = float(valor)
  formatado = f"{numero:,.2f}"
  return "R$ " + formatado.replace(",", "X").replace(".", ",").replace(
      "X", "."
  )


def normalizar_texto_busca(texto: str | None) -> str:
  if not texto:
    return ""
  nfkd = unicodedata.normalize("NFKD", str(texto).strip().lower())
  sem_acento = "".join(c for c in nfkd if not unicodedata.combining(c))
  return re.sub(r"\s+", " ", sem_acento).strip()


def limpar_ansi(texto: str) -> str:
  return re.sub(r"\033\[[0-9;]*m", "", texto or "")


def _dia_semana_str(data_iso: str) -> str:
  try:
    dt = datetime.strptime(str(data_iso).strip(), "%Y-%m-%d")
    return DIAS_SEMANA_PT.get(dt.weekday(), "")
  except ValueError:
    return ""


def normalizar_estado(estado: str | None = ESTADO_OFICINA) -> str | None:
  if not estado:
    return None
  uf = str(estado).strip().upper()
  if not uf or uf == "BR":
    return None
  return uf


def obter_sigla_unidade(estado: str | None = ESTADO_OFICINA) -> str:
  uf = normalizar_estado(estado)
  return uf if uf else "BR"


def obter_arquivo_agendamentos(estado: str | None = ESTADO_OFICINA) -> str:
  sigla = obter_sigla_unidade(estado)
  return f"{ARQUIVO_AGENDAMENTOS_PREFIXO}_{sigla}.txt"


def obter_arquivo_fornecedores(estado: str | None = ESTADO_OFICINA) -> str:
  sigla = obter_sigla_unidade(estado)
  return f"{ARQUIVO_FORNECEDORES_PREFIXO}_{sigla}.txt"


def obter_info_unidade(estado: str | None = ESTADO_OFICINA) -> dict[str, str]:
  uf = normalizar_estado(estado)
  sigla = obter_sigla_unidade(estado)
  if uf and uf in ENDERECOS_OFICINA:
    dados = ENDERECOS_OFICINA[uf]
    whatsapp_val = dados.get("WhatsApp") or dados.get(
        "whatsapp", WHATSAPP_PADRAO_OFICINA
    )
    return {
        "uf": sigla,
        "unidade": dados["unidade"],
        "endereco": dados["endereco"],
        "WhatsApp": whatsapp_val,
        "whatsapp": whatsapp_val,
        "arquivo_agendamentos": obter_arquivo_agendamentos(estado),
        "arquivo_fornecedores": obter_arquivo_fornecedores(estado),
    }
  return {
      "uf": sigla,
      "unidade": f"Unidade Auto Fácil ({sigla})",
      "endereco": ENDERECO_PADRAO_OFICINA,
      "WhatsApp": WHATSAPP_PADRAO_OFICINA,
      "whatsapp": WHATSAPP_PADRAO_OFICINA,
      "arquivo_agendamentos": obter_arquivo_agendamentos(estado),
      "arquivo_fornecedores": obter_arquivo_fornecedores(estado),
  }


def _obter_calendario_feriados(
    ano: int, estado: str | None = ESTADO_OFICINA
) -> holidays.HolidayBase:
  uf = normalizar_estado(estado)
  chave = (ano, uf)
  if chave not in _CACHE_FERIADOS_BR:
    try:
      _CACHE_FERIADOS_BR[chave] = holidays.country_holidays(
          "BR", years=ano, subdiv=uf, language="pt_BR"
      )
    except NotImplementedError:
      _CACHE_FERIADOS_BR[chave] = holidays.country_holidays(
          "BR", years=ano, subdiv=uf
      )
  return _CACHE_FERIADOS_BR[chave]


def obter_nome_feriado_br(
    data_str: str, estado: str | None = ESTADO_OFICINA
) -> str | None:
  try:
    dt = datetime.strptime(str(data_str).strip(), "%Y-%m-%d")
  except ValueError:
    return None
  calendario = _obter_calendario_feriados(dt.year, estado=estado)
  return calendario.get(dt.date())


def eh_feriado_br(
    data_str: str, estado: str | None = ESTADO_OFICINA
) -> bool:
  return obter_nome_feriado_br(data_str, estado=estado) is not None


def eh_dia_util_br(
    data_str: str, estado: str | None = ESTADO_OFICINA
) -> bool:
  try:
    dt = datetime.strptime(str(data_str).strip(), "%Y-%m-%d")
  except ValueError:
    return False
  if dt.weekday() >= 5:
    return False
  return not eh_feriado_br(dt.strftime("%Y-%m-%d"), estado=estado)


def _servico_esta_na_tabela(servico: str | None) -> bool:
  alvo_norm = normalizar_texto_busca(servico)
  if not alvo_norm:
    return False
  return any(
      normalizar_texto_busca(chave) == alvo_norm for chave in TABELA_PRECOS
  )


def _extrair_servico_tabela(texto: str | None) -> str | None:
  alvo_norm = normalizar_texto_busca(texto)
  if not alvo_norm:
    return None

  if normalizar_texto_busca(SERVICO_AVALIACAO_PRESENCIAL) in alvo_norm:
    return SERVICO_AVALIACAO_PRESENCIAL

  for chave in TABELA_PRECOS:
    chave_norm = normalizar_texto_busca(chave)
    if (
        chave_norm == alvo_norm
        or chave_norm in alvo_norm
        or alvo_norm in chave_norm
    ):
      return chave

  palavras_alvo = [
      p
      for p in re.findall(r"[a-z0-9']+", alvo_norm)
      if p not in STOPWORDS_SERVICO and len(p) > 2
  ]
  if not palavras_alvo:
    return None

  melhor_chave, melhor_score = None, 0
  for chave in TABELA_PRECOS:
    chave_norm = normalizar_texto_busca(chave)
    palavras_chave = set(re.findall(r"[a-z0-9']+", chave_norm))
    score = sum(
        1 for p in palavras_alvo if p in palavras_chave or p in chave_norm
    )
    if score > melhor_score:
      melhor_score = score
      melhor_chave = chave

  return melhor_chave if melhor_score > 0 else None


def _detectou_intencao_cancelamento(texto: str | None) -> bool:
  """Detecta intenção explícita de cancelar/desmarcar/excluir agendamento."""
  texto_norm = normalizar_texto_busca(texto)
  if not texto_norm:
    return False
  return bool(
      re.search(
          r"\b(?:cancelar|cancelamento|cancele|cancela|desmarcar|desmarcacao|excluir|exclusao|remover|remocao|anular)\b",
          texto_norm,
      )
  )


def _extrair_placa_do_texto(texto: str | None) -> str | None:
  """Extrai e normaliza uma placa válida caso esteja presente no texto."""
  if not texto:
    return None
  m_sep = re.search(
      r"\b([A-Za-z]{3})[-\s]?([0-9]{4}|[0-9][A-Za-z][0-9]{2})\b",
      str(texto),
      flags=re.IGNORECASE,
  )
  if m_sep:
    cand = normalizar_placa(f"{m_sep.group(1)}-{m_sep.group(2)}")
    if placa_valida(cand):
      return cand
  for tok in re.findall(r"\b[A-Za-z0-9-]{7,8}\b", str(texto)):
    cand = normalizar_placa(tok)
    if placa_valida(cand):
      return cand
  return None


def _possui_indicio_servico_nao_catalogado(texto: str | None) -> bool:
  if not texto:
    return False
  if _detectou_intencao_cancelamento(texto):
    return False
  if _extrair_placa_do_texto(texto) is not None:
    return False
  if _extrair_servico_tabela(texto) is not None:
    return False
  if extrair_data_explicita(texto) is not None:
    return False
  if normalizar_horario_str(texto) is not None:
    return False

  texto_norm = normalizar_texto_busca(texto)
  if not texto_norm:
    return False

  saudacoes_ou_comandos = {
      "oi",
      "ola",
      "olá",
      "bom dia",
      "boa tarde",
      "boa noite",
      "sim",
      "nao",
      "não",
      "ok",
      "sair",
      "ajuda",
      "cancelar",
      "cancelamento",
  }
  if texto_norm in saudacoes_ou_comandos:
    return False

  palavras = [
      p
      for p in re.findall(r"[a-z0-9']+", texto_norm)
      if p not in STOPWORDS_SERVICO and len(p) > 2
  ]
  return len(palavras) > 0


def _montar_resposta_servico_fora_tabela(
    servico_desc: str,
    data_str: str | None = None,
    horario_str: str | None = None,
) -> str:
  base = (
      f"O serviço '{servico_desc.strip()}' não consta na nossa tabela de"
      " serviços. Recomendamos visitar a oficina para uma análise presencial"
      f" do serviço. Podemos agendar como '{SERVICO_AVALIACAO_PRESENCIAL}'."
  )
  if data_str and horario_str:
    dia_sem = _dia_semana_str(data_str)
    rotulo = f"{data_str} ({dia_sem})" if dia_sem else data_str
    return (
        f"{base} Deseja prosseguir com o agendamento para {rotulo} às"
        f" {horario_str}hs?"
    )
  return base


def _extrair_nome_fornecedor(texto: str | None) -> str | None:
  if not texto:
    return None
  bruto = texto.strip()
  if not bruto or normalizar_texto_busca(bruto) in {
      "oi",
      "ola",
      "olá",
      "bom dia",
      "boa tarde",
      "boa noite",
      "sim",
      "s",
      "nao",
      "não",
      "n",
      "ok",
      "sair",
      "ajuda",
      "cancelar",
  }:
    return None

  if extrair_data_explicita(bruto) is not None and not re.search(
      r"\b(?:fornecedor|empresa|distribuidora|pecas|peças|visita)\b",
      normalizar_texto_busca(bruto),
  ):
    return None

  if (
      normalizar_horario_str(bruto) is not None
      and len(re.findall(r"[A-Za-zÀ-ÿ]+", bruto)) <= 2
  ):
    return None

  m_forn = re.search(
      r"(?:nome\s+da\s+empresa(?:/nome\s+do\s+fornecedor)?|fornecedor|empresa|distribuidora|representante)\s*[:\-]?\s*([A-Za-z0-9À-ÿ &./-]{2,100})",
      bruto,
      flags=re.IGNORECASE,
  )
  if m_forn:
    nome = re.sub(
        r"\s+(?:para|no|na|dia|as|às|horario|horário)\b.*$",
        "",
        m_forn.group(1).strip(),
        flags=re.IGNORECASE,
    ).strip(" .,-")
    if len(nome) >= 2:
      return nome

  limpo = re.sub(r"\b\d{4}-\d{2}-\d{2}\b", " ", bruto)
  limpo = re.sub(r"\b\d{1,2}/\d{1,2}(?:/\d{2,4})?\b", " ", limpo)
  limpo = re.sub(
      r"\b\d{1,2}\s*(?:/|de)?\s*[a-z]{3,9}(?:\s*(?:/|de)\s*\d{2,4})?\b",
      " ",
      limpo,
      flags=re.IGNORECASE,
  )
  limpo = re.sub(
      r"\b(?:hoje|hj|amanha|amanhã|depois\s+de\s+amanha)\b",
      " ",
      limpo,
      flags=re.IGNORECASE,
  )
  limpo = re.sub(
      r"\b(?:proxima|próxima|proximo|próximo|passada|passado|esta|este|essa|esse)\b",
      " ",
      limpo,
      flags=re.IGNORECASE,
  )
  limpo = re.sub(
      r"\b(?:segunda|terca|terça|quarta|quinta|sexta|sabado|sábado|domingo)(?:[\s-]+feira)?\b",
      " ",
      limpo,
      flags=re.IGNORECASE,
  )
  limpo = re.sub(
      r"\b\d{1,2}\s*(?::\d{2}|hs|h|horas|hora)\b",
      " ",
      limpo,
      flags=re.IGNORECASE,
  )
  limpo = re.sub(
      r"\b(?:quero|gostaria|preciso|marcar|agendar|visita|visitar|uma|um|de|da|do|para|as|às|no|na|em|dia|horario|horário|por\s+favor|obrigado|obrigada)\b",
      " ",
      limpo,
      flags=re.IGNORECASE,
  )
  limpo = re.sub(r"\s+", " ", limpo).strip(" .,-")
  palavras_validas = [
      p
      for p in limpo.split()
      if normalizar_texto_busca(p)
      not in {
          "proxima",
          "proximo",
          "passada",
          "passado",
          "esta",
          "este",
          "essa",
          "esse",
          "quarta",
          "quinta",
          "sexta",
          "segunda",
          "terca",
          "sabado",
          "domingo",
          "feira",
          "visita",
          "agendar",
          "horario",
          "horarios",
      }
  ]
  limpo_final = " ".join(palavras_validas).strip(" .,-")
  if len(limpo_final) >= 2 and re.search(r"[A-Za-zÀ-ÿ]{2,}", limpo_final):
    return limpo_final
  return None


def obter_instrucao_sistema(
    tipo_usuario: str, estado: str | None = ESTADO_OFICINA
) -> str:
  agora = datetime.now()
  hoje = agora.strftime("%Y-%m-%d")
  dia_semana_hoje = DIAS_SEMANA_PT.get(agora.weekday(), "")
  uf_ativa = normalizar_estado(estado)
  info_unidade = obter_info_unidade(uf_ativa)
  nome_feriado_hoje = obter_nome_feriado_br(hoje, estado=uf_ativa)
  info_feriado_hoje = (
      f" (FERIADO: {nome_feriado_hoje} — oficina fechada)"
      if nome_feriado_hoje
      else ""
  )
  hora_atual = agora.strftime("%H:%M")
  grade_str = ", ".join(GRADE_HORARIOS_PADRAO)
  local_regra = f"Brasil ({uf_ativa})" if uf_ativa else "Brasil"

  if normalizar_texto_busca(tipo_usuario) == "fornecedor":
    return (
        f"Você é o assistente virtual da oficina AUTO FÁCIL. Hoje é {hoje} ({dia_semana_hoje}){info_feriado_hoje} e agora são {hora_atual}. "
        "Você está atendendo um FORNECEDOR.\n"
        f"Estado definido (feriados, unidade física e agenda): {info_unidade['uf']} | "
        f"{info_unidade['unidade']} | Endereço físico: {info_unidade['endereco']} | "
        f"WhatsApp: {info_unidade['WhatsApp']} | Arquivo de fornecedores: {info_unidade['arquivo_fornecedores']}.\n"
        "Regras obrigatórias para FORNECEDOR:\n"
        "1. O atendimento a fornecedores destina-se exclusivamente ao agendamento de visita presencial na oficina.\n"
        f"2. Os ÚNICOS horários aceitáveis para visita são os da grade oficial: {grade_str}, de segunda a sexta (exceto feriados da UF {info_unidade['uf']} e fins de semana).\n"
        f"3. Os registros arquivados contêm apenas: Nome da Empresa/Nome do Fornecedor, data e horário da visita agendada (em {info_unidade['arquivo_fornecedores']}). Não há serviços, preços de tabela ou placas de veículos de clientes.\n"
        "4. Antes de concluir ou gravar a visita, solicite ou confirme Nome da Empresa/Nome do Fornecedor.\n"
        "5. Todas as demais solicitações de fornecedores (cotações, entregas especiais, negociações, documentos, etc.) devem ser tratadas presencialmente na unidade.\n"
        "6. Sempre que o fornecedor perguntar ou quiser agendar visita, chame 'verificar_horarios_disponiveis' sem informar serviço de cliente.\n"
        "7. Responda sempre em português do Brasil, de forma objetiva e clara."
    )

  return (
      f"Você é o assistente virtual da oficina AUTO FÁCIL. Hoje é {hoje} ({dia_semana_hoje}){info_feriado_hoje} e agora são {hora_atual}. "
      f"Você está atendendo um {tipo_usuario}.\n"
      f"Estado definido (feriados, unidade física e agenda): {info_unidade['uf']} | "
      f"{info_unidade['unidade']} | Endereço físico: {info_unidade['endereco']} | "
      f"WhatsApp: {info_unidade['WhatsApp']} | Arquivo de agenda: {info_unidade['arquivo_agendamentos']}.\n"
      "Regras obrigatórias:\n"
      "1. Sempre que o usuário perguntar sobre horários, datas, disponibilidade ou quiser agendar, VOCÊ DEVE chamar 'verificar_horarios_disponiveis'.\n"
      f"2. O estado definido ({local_regra}) governa TANTO os feriados aplicáveis (segunda a sexta, exceto feriados nacionais e estaduais da UF) QUANTO a localização física da oficina AUTO FÁCIL, seu WhatsApp ({info_unidade['WhatsApp']}) e seu arquivo de agendamentos ({info_unidade['arquivo_agendamentos']}). Em feriados e fins de semana a oficina está FECHADA.\n"
      f"3. Os ÚNICOS horários aceitáveis pela oficina são os da grade oficial: {grade_str}.\n"
      "4. NUNCA aceite, sugira ou pergunte se o cliente quer agendar um horário que não esteja em 'horarios_livres' ou que não pertença à grade oficial.\n"
      "5. NUNCA calcule dias da semana por conta própria; use exclusivamente o campo 'dia_semana' ou 'proximo_dia_util_semana' retornado pela ferramenta.\n"
      "6. Se 'horarios_livres' contiver horários (ex: ['08:00', ...]), NUNCA diga que não há disponibilidade naquela data — liste exatamente os horários livres retornados.\n"
      "7. Se o horário solicitado não estiver em 'horarios_livres' (ou 'disponivel' for false), informe claramente que esse horário não está disponível/aceito e liste EXATAMENTE os horários em 'horarios_livres' daquela data.\n"
      "8. Nunca invente que um horário está 'marcado' se isso não veio no retorno da ferramenta.\n"
      "9. Nunca diga que o agendamento já foi realizado ou confirmado por conta própria; a confirmação depende de intervenção humana com confirmação (S/N) e placa do veículo.\n"
      "10. Se 'sem_expediente' for true ou 'horarios_livres' estiver vazio, informe que não há horários naquela data (citando se for feriado ou fim de semana) e pergunte se deseja verificar 'proximo_dia_util'.\n"
      "11. PROIBIDO sugerir, chutar, propor ou assumir serviços. A ordem é sempre: (1) Data -> (2) Horário -> (3) Serviço solicitado pelo cliente. Quando o horário estiver disponível e o cliente ainda não tiver solicitado nenhum serviço, apenas pergunte qual serviço ele deseja realizar.\n"
      f"12. Quando perguntarem preço/valor/orçamento ou informarem um serviço, chame 'consultar_orcamento'. Se o serviço não constar na tabela, oriente visitar a oficina para análise presencial e informe que pode agendar como '{SERVICO_AVALIACAO_PRESENCIAL}'. Quando quiserem cancelar, chame 'preparar_cancelamento'.\n"
      f"13. O estado definido determina simultaneamente o calendário de feriados, o endereço físico ({info_unidade['endereco']}) e o WhatsApp ({info_unidade['WhatsApp']}) da unidade AUTO FÁCIL. Quando o estado for alterado, o atendimento passa a ser realizado por outra unidade e você deve usar o novo endereço físico, o novo WhatsApp e os feriados da nova UF.\n"
      "14. Responda sempre em português do Brasil, de forma objetiva e clara."
  )


def normalizar_placa(placa_raw: str | None) -> str:
  if not placa_raw:
    return ""
  limpa = re.sub(r"[^A-Za-z0-9]", "", str(placa_raw)).upper()
  if len(limpa) == 7:
    return f"{limpa[:3]}-{limpa[3:]}"
  return limpa


def placa_valida(placa: str | None) -> bool:
  if not placa:
    return False
  return bool(
      re.fullmatch(
          r"[A-Z]{3}-([0-9]{4}|[0-9][A-Z][0-9]{2})", placa.strip().upper()
      )
  )


def normalizar_horario_str(horario_raw: str | None) -> str | None:
  if not horario_raw:
    return None
  texto = normalizar_texto_busca(horario_raw)
  if texto in ("", "none", "null", "hoje", "hj", "amanha", "amanhã"):
    return None

  texto = re.sub(r"\b\d{4}-\d{2}-\d{2}\b", " ", texto)
  texto = re.sub(r"\b\d{1,2}/\d{1,2}(?:/\d{2,4})?\b", " ", texto)
  texto = re.sub(r"\b\d{1,2}\s*(?:/|de)?\s*[a-z]{3,9}\b", " ", texto)
  texto = re.sub(r"\bdia\s+\d{1,2}\b", " ", texto)
  texto = texto.strip()

  m_hm = re.search(r"\b(\d{1,2})\s*[:h]\s*(\d{2})\b", texto)
  if m_hm:
    hora, minuto = int(m_hm.group(1)), int(m_hm.group(2))
    return (
        f"{hora:02d}:{minuto:02d}"
        if (0 <= hora <= 23 and 0 <= minuto <= 59)
        else None
    )

  m_h = re.search(r"\b(\d{1,2})\s*(?:hs|h|horas|hora)\b", texto) or re.fullmatch(
      r"(\d{1,2})", texto
  )
  if m_h:
    hora = int(m_h.group(1))
    return f"{hora:02d}:00" if 0 <= hora <= 23 else None

  return None


def _resolver_dia_da_semana_futuro(
    alvo_weekday: int, base_dt: datetime, hoje_dt: datetime
) -> str:
  if alvo_weekday == base_dt.weekday() and base_dt.date() == hoje_dt.date():
    delta_dias = 7
  else:
    delta_dias = (alvo_weekday - base_dt.weekday()) % 7
    if delta_dias == 0:
      delta_dias = 7
  return (base_dt + timedelta(days=delta_dias)).strftime("%Y-%m-%d")


def extrair_data_explicita(
    texto_raw: str | None, data_padrao: str | None = None
) -> str | None:
  if not texto_raw:
    return None

  hoje_dt = datetime.now()
  base_str = data_padrao or hoje_dt.strftime("%Y-%m-%d")
  try:
    base_dt = datetime.strptime(base_str, "%Y-%m-%d")
  except ValueError:
    base_dt = hoje_dt

  texto = normalizar_texto_busca(texto_raw)
  if not texto or texto in ("none", "null"):
    return None

  if re.search(r"\bdepois\s+de\s+amanha\b", texto):
    return (hoje_dt + timedelta(days=2)).strftime("%Y-%m-%d")
  if re.search(r"\bamanha\b", texto):
    return (hoje_dt + timedelta(days=1)).strftime("%Y-%m-%d")
  if re.search(r"\b(?:hoje|hj)\b", texto):
    return hoje_dt.strftime("%Y-%m-%d")

  m_iso = re.search(r"\b(\d{4})-(\d{2})-(\d{2})\b", texto)
  if m_iso:
    return m_iso.group(0)

  m_mes_txt = re.search(
      r"\b(\d{1,2})\s*(?:/|de)?\s*([a-z]{3,9})(?:\s*(?:/|de)\s*(\d{2,4}))?\b",
      texto,
  )
  if m_mes_txt and m_mes_txt.group(2) in MESES_PT:
    dia = int(m_mes_txt.group(1))
    mes = MESES_PT[m_mes_txt.group(2)]
    ano = int(m_mes_txt.group(3)) if m_mes_txt.group(3) else hoje_dt.year
    if ano < 100:
      ano += 2000
    try:
      dt = datetime(ano, mes, dia)
      if not m_mes_txt.group(3) and dt.date() < hoje_dt.date():
        dt = datetime(ano + 1, mes, dia)
      return dt.strftime("%Y-%m-%d")
    except ValueError:
      return None

  m_br = re.search(r"\b(\d{1,2})/(\d{1,2})(?:/(\d{2,4}))?\b", texto)
  if m_br:
    dia = int(m_br.group(1))
    mes = int(m_br.group(2))
    ano = int(m_br.group(3)) if m_br.group(3) else hoje_dt.year
    if ano < 100:
      ano += 2000
    try:
      dt = datetime(ano, mes, dia)
      if not m_br.group(3) and dt.date() < hoje_dt.date():
        dt = datetime(ano + 1, mes, dia)
      return dt.strftime("%Y-%m-%d")
    except ValueError:
      return None

  m_sem = re.search(
      r"\b(segunda|terca|quarta|quinta|sexta|sabado|domingo)(?:[\s-]+feira)?\b",
      texto,
  )
  if m_sem and m_sem.group(1) in WEEKDAY_ALIAS_MAP:
    alvo_wd = WEEKDAY_ALIAS_MAP[m_sem.group(1)]
    return _resolver_dia_da_semana_futuro(alvo_wd, base_dt, hoje_dt)

  m_dia = re.search(r"\bdia\s+(\d{1,2})\b", texto) or re.fullmatch(
      r"\s*(\d{1,2})\s*", texto
  )
  if m_dia:
    dia = int(m_dia.group(1))
    ano, mes = base_dt.year, base_dt.month
    if dia < base_dt.day:
      if mes == 12:
        ano, mes = ano + 1, 1
      else:
        mes += 1
    try:
      return datetime(ano, mes, dia).strftime("%Y-%m-%d")
    except ValueError:
      return None

  return None


def normalizar_data_str(
    data_raw: str | None, data_padrao: str | None = None
) -> str:
  base_str = data_padrao or datetime.now().strftime("%Y-%m-%d")
  extraida = extrair_data_explicita(data_raw, data_padrao=base_str)
  return extraida if extraida else base_str


def obter_detalhes_servico(servico: str | None) -> dict | None:
  alvo_norm = normalizar_texto_busca(servico)
  if not alvo_norm:
    return None
  if alvo_norm == normalizar_texto_busca(SERVICO_AVALIACAO_PRESENCIAL):
    return {"preco": None, "tempo": None}

  for chave, info in TABELA_PRECOS.items():
    if normalizar_texto_busca(chave) == alvo_norm:
      return info

  for chave, info in TABELA_PRECOS.items():
    chave_norm = normalizar_texto_busca(chave)
    if alvo_norm in chave_norm or chave_norm in alvo_norm:
      return info

  palavras_alvo = [
      p
      for p in re.findall(r"[a-z0-9']+", alvo_norm)
      if p not in STOPWORDS_SERVICO and len(p) > 1
  ]
  if not palavras_alvo:
    return None

  melhor_info = None
  maior_score = 0
  for chave, info in TABELA_PRECOS.items():
    chave_norm = normalizar_texto_busca(chave)
    palavras_chave = set(re.findall(r"[a-z0-9']+", chave_norm))
    score = sum(
        1 for p in palavras_alvo if p in palavras_chave or p in chave_norm
    )
    if score > maior_score:
      maior_score = score
      melhor_info = info

  return melhor_info if maior_score > 0 else None


def obter_proximo_dia_util(
    data_str: str, estado: str | None = ESTADO_OFICINA
) -> str:
  try:
    dt = datetime.strptime(str(data_str).strip(), "%Y-%m-%d") + timedelta(days=1)
  except ValueError:
    dt = datetime.now() + timedelta(days=1)
  while not eh_dia_util_br(dt.strftime("%Y-%m-%d"), estado=estado):
    dt += timedelta(days=1)
  return dt.strftime("%Y-%m-%d")


# =========================================================================
# PERSISTÊNCIA E LOGS (POR UNIDADE / ESTADO: agendamentos_XX.txt / Fornecedores_XX.txt)
# =========================================================================
def _parsear_linhas_arquivo_agendamentos(caminho_arquivo: str) -> list[dict]:
  if not os.path.exists(caminho_arquivo):
    return []
  registros = []
  with open(caminho_arquivo, "r", encoding="utf-8") as arq:
    for linha in arq:
      linha = linha.strip()
      if not linha:
        continue
      partes = [p.strip() for p in linha.split("|")]
      dados = {
          "servico": "",
          "data": "",
          "horario": "",
          "placa": "",
          "raw": linha,
          "arquivo": caminho_arquivo,
      }
      for p in partes:
        low = p.lower()
        if low.startswith("serviço:") or low.startswith("servico:"):
          dados["servico"] = p.split(":", 1)[1].strip()
        elif low.startswith("data:"):
          dados["data"] = p.split(":", 1)[1].strip()
        elif low.startswith("horario:") or low.startswith("horário:"):
          h_val = p.split(":", 1)[1].strip()
          dados["horario"] = normalizar_horario_str(h_val) or h_val
        elif low.startswith("placa:"):
          dados["placa"] = normalizar_placa(p.split(":", 1)[1].strip())
      registros.append(dados)
  return registros


def listar_agendamentos(estado: str | None = ESTADO_OFICINA) -> list[dict]:
  arquivo_unidade = obter_arquivo_agendamentos(estado)
  registros = _parsear_linhas_arquivo_agendamentos(arquivo_unidade)
  if registros or os.path.exists(arquivo_unidade):
    return registros
  return _parsear_linhas_arquivo_agendamentos(ARQUIVO_AGENDAMENTOS)


def listar_visitas_fornecedores(
    estado: str | None = ESTADO_OFICINA,
) -> list[dict]:
  caminho = obter_arquivo_fornecedores(estado)
  if not os.path.exists(caminho):
    return []
  registros = []
  with open(caminho, "r", encoding="utf-8") as arq:
    for linha in arq:
      linha = linha.strip()
      if not linha:
        continue
      partes = [p.strip() for p in linha.split("|")]
      dados = {
          "fornecedor": "",
          "data": "",
          "horario": "",
          "raw": linha,
          "arquivo": caminho,
      }
      for p in partes:
        low = p.lower()
        if (
            low.startswith("nome da empresa/nome do fornecedor:")
            or low.startswith("fornecedor:")
            or low.startswith("nome do fornecedor:")
        ):
          dados["fornecedor"] = p.split(":", 1)[1].strip()
        elif low.startswith("data:"):
          dados["data"] = p.split(":", 1)[1].strip()
        elif low.startswith("horario:") or low.startswith("horário:"):
          h_val = p.split(":", 1)[1].strip()
          dados["horario"] = normalizar_horario_str(h_val) or h_val
      registros.append(dados)
  return registros


def salvar_visita_fornecedor(
    fornecedor: str,
    data: str,
    horario: str,
    estado: str | None = ESTADO_OFICINA,
) -> None:
  horario_norm = normalizar_horario_str(horario) or horario.strip()
  fornecedor_limpo = fornecedor.strip()
  linha = (
      "Nome da Empresa/Nome do Fornecedor:"
      f" {fornecedor_limpo} | Data: {data.strip()} | Horario: {horario_norm}"
  )
  caminho = obter_arquivo_fornecedores(estado)
  with open(caminho, "a", encoding="utf-8") as arq:
    arq.write(linha + "\n")


def obter_horarios_validos(
    data_str: str,
    estado: str | None = ESTADO_OFICINA,
    tipo_usuario: str = "Cliente",
) -> list[str]:
  try:
    dt = datetime.strptime(data_str, "%Y-%m-%d")
  except ValueError:
    return []

  if not eh_dia_util_br(dt.strftime("%Y-%m-%d"), estado=estado):
    return []

  agora = datetime.now()
  data_hoje = agora.strftime("%Y-%m-%d")

  if data_str == data_hoje and agora.hour >= HORA_ENCERRAMENTO_EXPEDIENTE:
    return []

  if normalizar_texto_busca(tipo_usuario) == "fornecedor":
    ocupados = {
        r["horario"]
        for r in listar_visitas_fornecedores(estado=estado)
        if r["data"] == data_str and r["horario"]
    }
  else:
    ocupados = {
        r["horario"]
        for r in listar_agendamentos(estado=estado)
        if r["data"] == data_str and r["horario"]
    }

  livres = []
  for h in GRADE_HORARIOS_PADRAO:
    if h in ocupados:
      continue
    if data_str == data_hoje:
      hora_h = int(h.split(":")[0])
      if hora_h <= agora.hour:
        continue
    livres.append(h)

  return livres


def salvar_agendamento_confirmado(
    detalhes: str,
    data: str = "",
    horario: str = "",
    servico: str = "",
    placa: str = "",
    estado: str | None = ESTADO_OFICINA,
) -> None:
  horario_norm = normalizar_horario_str(horario) or horario
  placa_norm = normalizar_placa(placa)
  linha = (
      detalhes
      if detalhes
      else (
          f"Serviço: {servico} | Data: {data} | Horario: {horario_norm} |"
          f" Placa: {placa_norm}"
      )
  )
  arquivo_unidade = obter_arquivo_agendamentos(estado)
  with open(arquivo_unidade, "a", encoding="utf-8") as arq:
    arq.write(linha + "\n")


def _remover_de_arquivo_especifico(
    caminho_arquivo: str, data_alvo: str, horario_alvo: str, placa_alvo: str
) -> bool:
  if not os.path.exists(caminho_arquivo):
    return False
  removido = False
  novas_linhas = []

  with open(caminho_arquivo, "r", encoding="utf-8") as arq:
    linhas = arq.readlines()

  for linha in linhas:
    texto = linha.strip()
    if not texto:
      continue
    partes = [p.strip() for p in texto.split("|")]
    r_data, r_hora, r_placa = "", "", ""
    for p in partes:
      low = p.lower()
      if low.startswith("data:"):
        r_data = p.split(":", 1)[1].strip()
      elif low.startswith("horario:") or low.startswith("horário:"):
        r_hora = (
            normalizar_horario_str(p.split(":", 1)[1].strip())
            or p.split(":", 1)[1].strip()
        )
      elif low.startswith("placa:"):
        r_placa = normalizar_placa(p.split(":", 1)[1].strip())

    if (
        not removido
        and r_data == data_alvo
        and r_hora == horario_alvo
        and r_placa == placa_alvo
    ):
      removido = True
      continue
    novas_linhas.append(linha if linha.endswith("\n") else linha + "\n")

  if removido:
    with open(caminho_arquivo, "w", encoding="utf-8") as arq:
      arq.writelines(novas_linhas)

  return removido


def cancelar_agendamento_por_data_hora_placa(
    data: str,
    horario: str,
    placa: str,
    estado: str | None = ESTADO_OFICINA,
) -> bool:
  horario_alvo = normalizar_horario_str(horario) or horario.strip()
  placa_alvo = normalizar_placa(placa)
  data_alvo = data.strip()

  arquivo_unidade = obter_arquivo_agendamentos(estado)
  if _remover_de_arquivo_especifico(
      arquivo_unidade, data_alvo, horario_alvo, placa_alvo
  ):
    return True
  return _remover_de_arquivo_especifico(
      ARQUIVO_AGENDAMENTOS, data_alvo, horario_alvo, placa_alvo
  )


def salvar_atendimento(user_input: str, resposta_final: str) -> None:
  timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
  registro = (
      f"[{timestamp}] Cliente: {user_input}\n"
      f"[{timestamp}] Assistente: {limpar_ansi(resposta_final)}\n"
      f"{'-' * 60}\n"
  )
  with open(ARQUIVO_CONVERSA, "a", encoding="utf-8") as arq:
    arq.write(registro)


def imprimir_assistente(mensagem: str) -> None:
  print(f"\n{NEGRITO}{AMARELO}[🚗 AUTO FÁCIL] Assistente: {mensagem}{RESET}\n")


def registrar_turno(
    historico: list, user_input: str, resposta_final: str
) -> None:
  historico.append({"role": "user", "content": user_input})
  historico.append({"role": "assistant", "content": limpar_ansi(resposta_final)})
  salvar_atendimento(user_input, resposta_final)


def encerrar_sessao_llm(
    historico: list,
    user_input: str,
    tipo_usuario: str = "Cliente",
) -> str:
  msg_saida = f"Agradecemos o contato, {tipo_usuario}. Até logo!"
  historico.clear()
  salvar_atendimento(user_input, msg_saida)
  return msg_saida


def chamar_llm(historico: list, usar_tools: bool = True):
  kwargs = {
      "model": MODELO_IA,
      "messages": historico,
  }
  if usar_tools:
    kwargs["tools"] = TOOLS_AUTO_FACIL
  return ollama.chat(**kwargs)


def _emitir_mensagem_ui_imediata(
    callbacks_ui: dict | None, mensagem: str
) -> None:
  if callbacks_ui and callbacks_ui.get("notificar_mensagem"):
    callbacks_ui["notificar_mensagem"](mensagem)


# =========================================================================
# CONFIRMAÇÃO E CANCELAMENTO (TERMINAL + CALLBACKS DESACOPLADOS DA UI)
# =========================================================================
def confirmar_e_salvar_visita_fornecedor(
    data_req: str,
    horario_req: str,
    fornecedor_req: str | None,
    horarios_livres: list,
    callbacks_ui: dict | None = None,
    estado: str | None = ESTADO_OFICINA,
) -> tuple[str, bool]:
  if callbacks_ui and callbacks_ui.get("pedir_placa"):
    sugestao_nome = (fornecedor_req or "").strip()
    prompt_nome = (
        f"Visita para {data_req} às {horario_req}hs.\n"
        "Informe Nome da Empresa/Nome do Fornecedor:"
    )
    entrada_nome = callbacks_ui["pedir_placa"](prompt_nome)
    if entrada_nome is None:
      return (
          f"{VERMELHO}Visita para {horario_req} não confirmada. "
          f"Horários livres: {', '.join(horarios_livres)}hs.{RESET}"
      ), False
    nome_forn = entrada_nome.strip() or sugestao_nome
    if not nome_forn:
      if callbacks_ui.get("notificar_erro"):
        callbacks_ui["notificar_erro"](
            "Informe Nome da Empresa/Nome do Fornecedor para concluir o"
            " agendamento."
        )
      return (
          f"{VERMELHO}Visita para {horario_req} não confirmada. "
          f"Horários livres: {', '.join(horarios_livres)}hs.{RESET}"
      ), False

    resumo = (
        "Confirmar visita presencial de"
        f" '{nome_forn}' para {data_req}"
        f" às {horario_req}hs?"
    )
    confirmou = bool(callbacks_ui["pedir_confirmacao"](resumo))
    if confirmou:
      salvar_visita_fornecedor(
          nome_forn, data_req, horario_req, estado=estado
      )
      return (
          f"{VERDE}Visita de '{nome_forn}' em {data_req} às {horario_req}hs"
          f" confirmada com sucesso!{RESET}"
      ), True
    return (
        f"{VERMELHO}Visita para {horario_req} não confirmada. "
        f"Horários livres: {', '.join(horarios_livres)}hs.{RESET}"
    ), False

  nome_forn = (fornecedor_req or "").strip()
  if not nome_forn:
    nome_forn = input(
        f"\n{NEGRITO}{AMARELO}[🚗 AUTO FÁCIL] Informe Nome da Empresa/Nome do"
        f" Fornecedor: {RESET}"
    ).strip()
  if not nome_forn:
    return (
        f"{VERMELHO}Visita para {horario_req} não confirmada. "
        f"Horários livres: {', '.join(horarios_livres)}hs.{RESET} "
    ), False

  resumo = (
      f"O fornecedor '{nome_forn}' quer agendar visita presencial "
      f"para {data_req} às {horario_req}hs."
  )
  print(f"\n{NEGRITO}{AMARELO}[🚗 AUTO FÁCIL] {resumo}{RESET}")
  confirmacao = (
      input(
          f"\n{NEGRITO}{AMARELO}[🚗 AUTO FÁCIL] Confirmar visita presencial?"
          f" (S/N): {RESET}"
      )
      .strip()
      .upper()
  )
  if confirmacao == "S":
    salvar_visita_fornecedor(nome_forn, data_req, horario_req, estado=estado)
    msg = (
        f"{VERDE}Visita de '{nome_forn}' em {data_req} às {horario_req}hs"
        f" confirmada com sucesso!{RESET}"
    )
    return msg, True
  return (
      f"{VERMELHO}Visita para {horario_req} não confirmada. "
      f"{AMARELO}Horários livres: {', '.join(horarios_livres)}hs.{RESET} "
  ), False


def confirmar_e_salvar_agendamento(
    data_req: str,
    horario_req: str,
    servico_req: str,
    horarios_livres: list,
    callbacks_ui: dict | None = None,
    estado: str | None = ESTADO_OFICINA,
    ja_exibiu_confirmacao_ui: list[bool] | None = None,
) -> tuple[str, bool]:
  detalhes_srv = obter_detalhes_servico(servico_req)
  na_tabela = _servico_esta_na_tabela(servico_req)
  info_preco_tempo = ""
  if na_tabela and detalhes_srv:
    partes_info = []
    if detalhes_srv.get("preco") is not None:
      partes_info.append(f"Valor: {formatar_moeda_br(detalhes_srv['preco'])}")
    if detalhes_srv.get("tempo"):
      partes_info.append(f"Tempo médio: {detalhes_srv['tempo']}")
    if partes_info:
      info_preco_tempo = f" ({' | '.join(partes_info)})"

  resumo = (
      f"O cliente quer agendar '{servico_req}'{info_preco_tempo}"
      f" para {data_req} às {horario_req}hs."
  )

  if callbacks_ui and callbacks_ui.get("pedir_confirmacao"):
    confirmou = bool(
        callbacks_ui["pedir_confirmacao"](f"{resumo}\n\nConfirmar agendamento?")
    )
    if confirmou:
      placa_veiculo = ""
      while not placa_valida(placa_veiculo):
        entrada_placa = callbacks_ui["pedir_placa"](
            "Informe a placa do veículo (ex: ABC-1234 ou ABC1D23):"
        )
        if entrada_placa is None:
          return (
              f"Agendamento para {horario_req} não confirmado. "
              f"Horários livres: {', '.join(horarios_livres)}hs."
          ), False
        placa_veiculo = normalizar_placa(entrada_placa)
        if not placa_valida(placa_veiculo) and callbacks_ui.get("notificar_erro"):
          callbacks_ui["notificar_erro"](
              "Placa inválida! Use o formato XXX-nnnn ou XXX-nXnn."
          )

      detalhes = (
          f"Serviço: {servico_req} | Data: {data_req} | Horario: {horario_req}"
          f" | Placa: {placa_veiculo}"
      )
      salvar_agendamento_confirmado(
          detalhes,
          data=data_req,
          horario=horario_req,
          servico=servico_req,
          placa=placa_veiculo,
          estado=estado,
      )
      msg_ok = (
          f"{VERDE}Agendamento para {servico_req} (Placa: {placa_veiculo}) "
          f"em {data_req} às {horario_req}hs confirmado com sucesso!{RESET}"
      )
      _emitir_mensagem_ui_imediata(callbacks_ui, msg_ok)
      if ja_exibiu_confirmacao_ui is not None:
        ja_exibiu_confirmacao_ui.append(True)
      return msg_ok, True

    return (
        f"{VERMELHO}Agendamento para {horario_req} não confirmado. "
        f"Horários livres: {', '.join(horarios_livres)}hs.{RESET}"
    ), False

  print(f"\n{NEGRITO}{AMARELO}[🚗 AUTO FÁCIL] {resumo}{RESET}")
  confirmacao = (
      input(
          f"\n{NEGRITO}{AMARELO}[🚗 AUTO FÁCIL] Confirmar agendamento?"
          f" (S/N): {RESET}"
      )
      .strip()
      .upper()
  )

  if confirmacao == "S":
    placa_veiculo = ""
    while not placa_valida(placa_veiculo):
      entrada_placa = input(
          f"\n{NEGRITO}{AMARELO}[🚗 AUTO FÁCIL] Informe a placa do veículo (ex:"
          f" ABC-1234 ou ABC1D23): {RESET}"
      )
      placa_veiculo = normalizar_placa(entrada_placa)
      if not placa_valida(placa_veiculo):
        print(
            f"\n{NEGRITO}{VERMELHO}[🚗 AUTO FÁCIL] Placa inválida! Use o"
            f" formato XXX-nnnn ou XXX-nXnn.{RESET}"
        )

    detalhes = (
        f"Serviço: {servico_req} | Data: {data_req} | Horario: {horario_req} |"
        f" Placa: {placa_veiculo}"
    )
    salvar_agendamento_confirmado(
        detalhes,
        data=data_req,
        horario=horario_req,
        servico=servico_req,
        placa=placa_veiculo,
        estado=estado,
    )
    msg = (
        f"{VERDE}Agendamento para {servico_req} (Placa: {placa_veiculo}) "
        f"em {data_req} às {horario_req}hs confirmado com sucesso!{RESET}"
    )
    return msg, True

  msg = (
      f"{VERMELHO}Agendamento para {horario_req} não confirmado. "
      f"{AMARELO}Horários livres: {', '.join(horarios_livres)}hs.{RESET}"
  )
  return msg, False


def executar_cancelamento(
    placa_inicial: str | None,
    callbacks_ui: dict | None = None,
    estado: str | None = ESTADO_OFICINA,
) -> tuple[str, bool]:
  placa_alvo = normalizar_placa(placa_inicial or "")
  if not placa_valida(placa_alvo):
    placa_alvo = ""

  if callbacks_ui and callbacks_ui.get("pedir_placa"):
    while not placa_valida(placa_alvo):
      entrada_p = callbacks_ui["pedir_placa"](
          "Informe a placa do veículo para cancelar (ex: ABC-1234 ou ABC1D23):"
      )
      if entrada_p is None:
        return "Cancelamento abortado.", False
      placa_alvo = normalizar_placa(entrada_p)
      if not placa_valida(placa_alvo) and callbacks_ui.get("notificar_erro"):
        callbacks_ui["notificar_erro"](
            "Placa inválida! Use o formato XXX-nnnn ou XXX-nXnn."
        )

    agendamentos_placa = [
        r for r in listar_agendamentos(estado=estado) if r["placa"] == placa_alvo
    ]
    if not agendamentos_placa:
      return (
          f"Não encontrei nenhum agendamento confirmado para a placa"
          f" {placa_alvo}.",
          False,
      )

    if len(agendamentos_placa) == 1:
      alvo = agendamentos_placa[0]
    elif callbacks_ui.get("escolher_agendamento"):
      idx_escolhido = callbacks_ui["escolher_agendamento"](
          placa_alvo, agendamentos_placa
      )
      if idx_escolhido is None or not (
          0 <= idx_escolhido < len(agendamentos_placa)
      ):
        return "Cancelamento abortado.", False
      alvo = agendamentos_placa[idx_escolhido]
    else:
      alvo = agendamentos_placa[0]

    confirmou = bool(
        callbacks_ui["pedir_confirmacao"](
            f"Confirmar cancelamento do serviço '{alvo['servico']}' "
            f"na data {alvo['data']} às {alvo['horario']}hs (Placa:"
            f" {alvo['placa']})?"
        )
    )
    if confirmou:
      removido = cancelar_agendamento_por_data_hora_placa(
          alvo["data"], alvo["horario"], alvo["placa"], estado=estado
      )
      if removido:
        return (
            f"Agendamento da placa {alvo['placa']} em {alvo['data']} "
            f"às {alvo['horario']}hs cancelado com sucesso!"
        ), True
      return "Não foi possível remover o agendamento. Tente novamente.", False
    return "Cancelamento não confirmado. O agendamento foi mantido.", False

  while not placa_valida(placa_alvo):
    entrada_p = input(
        f"\n{NEGRITO}{AMARELO}[🚗 AUTO FÁCIL] Informe a placa do veículo (ex:"
        f" ABC-1234 ou ABC1D23): {RESET}"
    )
    placa_alvo = normalizar_placa(entrada_p)
    if not placa_valida(placa_alvo):
      print(
          f"\n{NEGRITO}{VERMELHO}[🚗 AUTO FÁCIL] Placa inválida! Use o formato"
          f" XXX-nnnn ou XXX-nXnn.{RESET}"
      )

  agendamentos_placa = [
      r for r in listar_agendamentos(estado=estado) if r["placa"] == placa_alvo
  ]
  if not agendamentos_placa:
    return (
        f"Não encontrei nenhum agendamento confirmado para a placa {placa_alvo}.",
        False,
    )

  if len(agendamentos_placa) == 1:
    alvo = agendamentos_placa[0]
  else:
    print(
        f"\n{NEGRITO}{AMARELO}[🚗 AUTO FÁCIL] Agendamentos encontrados para"
        f" {placa_alvo}:{RESET}"
    )
    for idx, r in enumerate(agendamentos_placa, start=1):
      print(
          f"  {idx}) Data: {r['data']} | Horário: {r['horario']} | Serviço:"
          f" {r['servico']}"
      )
    escolha_idx = input(
        f"\n{NEGRITO}{AMARELO}[🚗 AUTO FÁCIL] Digite o número para cancelar (ou"
        f" 0 para abortar): {RESET}"
    ).strip()
    if not escolha_idx.isdigit() or not (
        1 <= int(escolha_idx) <= len(agendamentos_placa)
    ):
      return "Cancelamento abortado.", False
    alvo = agendamentos_placa[int(escolha_idx) - 1]

  print(
      f"\n{NEGRITO}{AMARELO}[🚗 AUTO FÁCIL] Confirmar cancelamento do serviço"
      f" '{alvo['servico']}' na data {alvo['data']} às {alvo['horario']}hs"
      f" (Placa: {alvo['placa']})?{RESET}"
  )
  conf_canc = (
      input(
          f"\n{NEGRITO}{AMARELO}[🚗 AUTO FÁCIL] Confirmar cancelamento?"
          f" (S/N): {RESET}"
      )
      .strip()
      .upper()
  )

  if conf_canc == "S":
    removido = cancelar_agendamento_por_data_hora_placa(
        alvo["data"], alvo["horario"], alvo["placa"], estado=estado
    )
    if removido:
      return (
          f"{VERDE}Agendamento da placa {alvo['placa']} em {alvo['data']} "
          f"às {alvo['horario']}hs cancelado com sucesso!{RESET}"
      ), True
    return "Não foi possível remover o agendamento. Tente novamente.", False

  return "Cancelamento não confirmado. O agendamento foi mantido.", False


def _concluir_fluxo_cancelamento(
    placa_inicial: str | None,
    estado: dict,
    uf_ativa: str | None,
    user_input: str,
    historico: list,
    tentativas: int,
    perfil_ativo: str,
    callbacks_ui: dict | None = None,
) -> tuple[str | None, int, bool]:
  """Executa o cancelamento e atualiza estado, histórico e contagem de tentativas."""
  placa_candidata = placa_inicial or estado.get("placa_cancelamento_pendente")
  resposta_final, cancelado = executar_cancelamento(
      placa_candidata, callbacks_ui=callbacks_ui, estado=uf_ativa
  )
  resposta_limpa = limpar_ansi(resposta_final)
  historico.append({"role": "assistant", "content": resposta_limpa})
  salvar_atendimento(user_input, resposta_limpa)
  estado["placa_cancelamento_pendente"] = None

  if cancelado:
    estado["aguardando_cancelamento"] = False
    return resposta_final, 0, False

  estado["aguardando_cancelamento"] = True
  novas_tent = tentativas + 1
  if novas_tent >= LIMITE_TENTATIVAS:
    return _finalizar_por_limite_tentativas(historico, user_input, perfil_ativo)
  return resposta_final, novas_tent, False


# =========================================================================
# FERRAMENTAS (TOOLS) EXECUTADAS PELO PYTHON E DEVOLVIDAS À LLM
# =========================================================================
def tool_verificar_horarios_disponiveis(
    data: str | None = None,
    horario: str | None = None,
    servico: str | None = None,
    data_padrao: str | None = None,
    estado: str | None = ESTADO_OFICINA,
    tipo_usuario: str = "Cliente",
) -> dict:
  hoje_dt = datetime.now()
  data_atual_str = hoje_dt.strftime("%Y-%m-%d")

  uf_ativa = normalizar_estado(estado)
  info_unidade = obter_info_unidade(uf_ativa)
  data_req = normalizar_data_str(data, data_padrao=data_padrao)
  dia_sem = _dia_semana_str(data_req)
  nome_feriado = obter_nome_feriado_br(data_req, estado=uf_ativa)
  horario_norm = normalizar_horario_str(horario)
  eh_fornecedor = normalizar_texto_busca(tipo_usuario) == "fornecedor"
  servico_validado = (
      None
      if eh_fornecedor
      else (_extrair_servico_tabela(servico) if servico else None)
  )
  servico_nao_catalogado = bool(
      not eh_fornecedor
      and servico
      and servico_validado is None
      and _possui_indicio_servico_nao_catalogado(servico)
  )

  horarios_livres = obter_horarios_validos(
      data_req, estado=uf_ativa, tipo_usuario=tipo_usuario
  )
  arquivo_ref = (
      info_unidade["arquivo_fornecedores"]
      if eh_fornecedor
      else info_unidade["arquivo_agendamentos"]
  )
  if not horarios_livres:
    proximo_dia = obter_proximo_dia_util(data_req, estado=uf_ativa)
    return {
        "data": data_req,
        "dia_semana": dia_sem,
        "estado": info_unidade["uf"],
        "unidade": info_unidade["unidade"],
        "endereco": info_unidade["endereco"],
        "WhatsApp": info_unidade["WhatsApp"],
        "arquivo_agendamentos": arquivo_ref,
        "feriado": nome_feriado is not None,
        "nome_feriado": nome_feriado,
        "sem_expediente": True,
        "proximo_dia_util": proximo_dia,
        "proximo_dia_util_semana": _dia_semana_str(proximo_dia),
        "horarios_aceitaveis": GRADE_HORARIOS_PADRAO,
        "horarios_livres": [],
        "horario_solicitado": horario_norm,
        "horario_na_grade": bool(
            horario_norm and horario_norm in GRADE_HORARIOS_PADRAO
        ),
        "disponivel": False,
        "servico": servico_validado,
        "servico_nao_catalogado": servico_nao_catalogado,
        "servico_sugerido": (
            SERVICO_AVALIACAO_PRESENCIAL if servico_nao_catalogado else None
        ),
    }

  horario_na_grade = bool(horario_norm and horario_norm in GRADE_HORARIOS_PADRAO)
  horario_passado = False
  if horario_norm and data_req == data_atual_str:
    try:
      h_int, m_int = map(int, horario_norm.split(":"))
      if (h_int, m_int) <= (hoje_dt.hour, hoje_dt.minute):
        horario_passado = True
    except ValueError:
      pass

  disponivel = bool(
      horario_norm
      and horario_na_grade
      and horario_norm in horarios_livres
      and not horario_passado
  )

  return {
      "data": data_req,
      "dia_semana": dia_sem,
      "estado": info_unidade["uf"],
      "unidade": info_unidade["unidade"],
      "endereco": info_unidade["endereco"],
      "WhatsApp": info_unidade["WhatsApp"],
      "arquivo_agendamentos": arquivo_ref,
      "feriado": False,
      "nome_feriado": None,
      "sem_expediente": False,
      "horarios_aceitaveis": GRADE_HORARIOS_PADRAO,
      "horarios_livres": horarios_livres,
      "horario_solicitado": horario_norm,
      "horario_na_grade": horario_na_grade,
      "horario_passado": horario_passado,
      "disponivel": disponivel,
      "servico": servico_validado,
      "servico_nao_catalogado": servico_nao_catalogado,
      "servico_sugerido": (
          SERVICO_AVALIACAO_PRESENCIAL if servico_nao_catalogado else None
      ),
  }


def tool_consultar_orcamento(servico: str | None = None) -> dict:
  termo_norm = normalizar_texto_busca(servico)
  if not termo_norm or termo_norm in STOPWORDS_SERVICO:
    return {
        "encontrado_especifico": False,
        "servicos": [],
        "orientacao": (
            "Peça ao cliente para informar qual serviço específico deseja"
            " consultar sem sugerir serviços."
        ),
    }

  palavras_alvo = [
      p
      for p in re.findall(r"[a-z0-9']+", termo_norm)
      if p not in STOPWORDS_SERVICO and len(p) > 1
  ]

  resultados_pontuados = []
  for chave, info in TABELA_PRECOS.items():
    chave_norm = normalizar_texto_busca(chave)
    score = 0
    if termo_norm == chave_norm:
      score += 100
    elif termo_norm in chave_norm or chave_norm in termo_norm:
      score += 50

    for p in palavras_alvo:
      if p in chave_norm.split():
        score += 10
      elif p in chave_norm:
        score += 5

    if score > 0:
      resultados_pontuados.append((
          score,
          {
              "servico": chave,
              "preco": info.get("preco"),
              "preco_formatado": formatar_moeda_br(info.get("preco", 0.0)),
              "tempo": info.get("tempo"),
          },
      ))

  resultados_pontuados.sort(key=lambda item: item[0], reverse=True)
  encontrados = [item[1] for item in resultados_pontuados[:6]]

  if not encontrados:
    return {
        "encontrado_especifico": False,
        "servico_nao_catalogado": True,
        "termo_buscado": servico,
        "servico_sugerido": SERVICO_AVALIACAO_PRESENCIAL,
        "servicos": [],
        "orientacao": (
            "Serviço não consta na tabela. Oriente visitar a oficina para"
            " análise presencial e informe que pode agendar como"
            f" '{SERVICO_AVALIACAO_PRESENCIAL}'."
        ),
    }

  return {
      "encontrado_especifico": len(encontrados) == 1,
      "servico_nao_catalogado": False,
      "termo_buscado": servico,
      "servicos": encontrados,
  }


def tool_preparar_cancelamento(
    placa: str | None = None, estado: str | None = ESTADO_OFICINA
) -> dict:
  placa_norm = normalizar_placa(placa or "")
  if not placa_valida(placa_norm):
    return {"placa_valida": False, "placa": placa_norm, "agendamentos": []}
  registros = [
      r for r in listar_agendamentos(estado=estado) if r["placa"] == placa_norm
  ]
  return {
      "placa_valida": True,
      "placa": placa_norm,
      "agendamentos": registros,
  }


def _montar_resposta_fallback_agenda(
    res: dict, tipo_usuario: str = "Cliente"
) -> str:
  eh_fornecedor = normalizar_texto_busca(tipo_usuario) == "fornecedor"
  data_c = res.get("data", "")
  dia_sem = res.get("dia_semana") or _dia_semana_str(data_c)
  rotulo_data = f"{data_c} ({dia_sem})" if dia_sem else data_c
  livres = res.get("horarios_livres") or []

  if res.get("sem_expediente"):
    prox = res.get("proximo_dia_util")
    prox_sem = res.get("proximo_dia_util_semana") or (
        _dia_semana_str(prox) if prox else ""
    )
    rotulo_prox = f"{prox} ({prox_sem})" if prox and prox_sem else prox
    nome_fer = res.get("nome_feriado")
    if nome_fer:
      msg = (
          f"A oficina estará fechada em {rotulo_data} devido ao feriado"
          f" ({nome_fer})."
      )
    else:
      msg = f"Não há horários disponíveis para {rotulo_data}."
    if rotulo_prox:
      msg += (
          f" O próximo dia útil é {rotulo_prox}. Deseja verificar a"
          " disponibilidade para essa data?"
      )
    return msg

  hr_sol = res.get("horario_solicitado")
  if hr_sol and res.get("disponivel"):
    if eh_fornecedor:
      return (
          f"Horário {hr_sol} disponível para visita presencial em"
          f" {rotulo_data}! Informe Nome da Empresa/Nome do Fornecedor para"
          " confirmar."
      )
    if not res.get("servico"):
      return (
          f"Horário {hr_sol} disponível para {rotulo_data}! "
          "Qual serviço você gostaria de realizar?"
      )
    return (
        f"Horário {hr_sol} disponível para {rotulo_data} ({res['servico']})."
    )

  if hr_sol and not res.get("disponivel"):
    if not res.get("horario_na_grade"):
      msg = f"O horário {hr_sol} não é aceito para {rotulo_data}."
    else:
      msg = f"O horário {hr_sol} não está disponível para {rotulo_data}."
    if livres:
      msg += (
          f" Horários livres: {', '.join(livres)}hs. Qual horário você prefere?"
      )
    return msg

  if livres:
    return (
        f"Para {rotulo_data}, os horários livres são: {', '.join(livres)}hs. "
        "Qual horário você prefere?"
    )
  return f"Não há horários livres para {rotulo_data}."


def _resolver_resposta_agenda_segura(
    res_agenda: dict,
    resposta_llm: str,
    tem_servico_solicitado: bool = False,
    tipo_usuario: str = "Cliente",
) -> str:
  if res_agenda.get("sem_expediente"):
    return _montar_resposta_fallback_agenda(
        res_agenda, tipo_usuario=tipo_usuario
    )

  livres = res_agenda.get("horarios_livres") or []
  hr_sol = res_agenda.get("horario_solicitado")
  resp_norm = normalizar_texto_busca(resposta_llm)

  if hr_sol and not res_agenda.get("disponivel"):
    return _montar_resposta_fallback_agenda(
        res_agenda, tipo_usuario=tipo_usuario
    )

  if hr_sol and res_agenda.get("disponivel") and not tem_servico_solicitado:
    return _montar_resposta_fallback_agenda(
        res_agenda, tipo_usuario=tipo_usuario
    )

  if livres:
    if not hr_sol or res_agenda.get("disponivel"):
      return _montar_resposta_fallback_agenda(
          res_agenda, tipo_usuario=tipo_usuario
      )
    if (
        not resposta_llm
        or resp_norm.startswith("verificando")
        or "nao ha" in resp_norm
        or "indisponivel" in resp_norm
        or "sem horario" in resp_norm
        or "proximo dia util" in resp_norm
    ):
      return _montar_resposta_fallback_agenda(
          res_agenda, tipo_usuario=tipo_usuario
      )

  if not resposta_llm or resp_norm.startswith("verificando"):
    return _montar_resposta_fallback_agenda(
        res_agenda, tipo_usuario=tipo_usuario
    )
  return resposta_llm


def _finalizar_por_limite_tentativas(
    historico: list,
    user_input: str,
    tipo_usuario: str,
) -> tuple[str, int, bool]:
  msg_saida = encerrar_sessao_llm(
      historico, user_input, tipo_usuario=tipo_usuario
  )
  return msg_saida, LIMITE_TENTATIVAS, True


def _agenda_sem_horarios_disponiveis(res_agenda: dict | None) -> bool:
  if not res_agenda:
    return False
  return bool(
      res_agenda.get("sem_expediente") or not (res_agenda.get("horarios_livres") or [])
  )


def _processar_turno_fornecedor(
    user_input: str,
    historico: list,
    estado: dict,
    tentativas: int,
    uf_ativa: str | None,
    callbacks_ui: dict | None = None,
) -> tuple[str | None, int, bool]:
  if tentativas >= LIMITE_TENTATIVAS:
    return _finalizar_por_limite_tentativas(historico, user_input, "Fornecedor")

  if estado.get("aguardando_prox_dia") and estado.get("data_prox_dia"):
    if normalizar_texto_busca(user_input) in [
        "sim",
        "s",
        "ok",
        "pode",
        "claro",
        "quero",
        "com certeza",
        "por favor",
    ]:
      estado["aguardando_prox_dia"] = False
      estado["data_ativa"] = estado["data_prox_dia"]
      res = tool_verificar_horarios_disponiveis(
          data=estado["data_ativa"],
          horario=estado.get("horario_pendente"),
          data_padrao=estado["data_ativa"],
          estado=uf_ativa,
          tipo_usuario="Fornecedor",
      )
      resposta_final = _montar_resposta_fallback_agenda(
          res, tipo_usuario="Fornecedor"
      )
      historico.append({"role": "user", "content": user_input})
      historico.append({"role": "assistant", "content": resposta_final})
      salvar_atendimento(user_input, resposta_final)
      return resposta_final, tentativas, False
    estado["aguardando_prox_dia"] = False

  historico.append({"role": "user", "content": user_input})

  data_explicita_usuario = extrair_data_explicita(
      user_input, data_padrao=estado.get("data_ativa")
  )
  if data_explicita_usuario:
    estado["data_ativa"] = data_explicita_usuario

  horario_detectado = normalizar_horario_str(user_input)
  fornecedor_informado = _extrair_nome_fornecedor(user_input)
  if fornecedor_informado:
    estado["fornecedor_pendente"] = fornecedor_informado

  if horario_detectado:
    res_agenda = tool_verificar_horarios_disponiveis(
        data=estado["data_ativa"],
        horario=horario_detectado,
        data_padrao=estado["data_ativa"],
        estado=uf_ativa,
        tipo_usuario="Fornecedor",
    )
    estado["data_ativa"] = res_agenda["data"]
    if res_agenda.get("sem_expediente"):
      estado["aguardando_prox_dia"] = True
      estado["data_prox_dia"] = res_agenda.get("proximo_dia_util")
      novas_tent = tentativas + 1
      if novas_tent >= LIMITE_TENTATIVAS:
        return _finalizar_por_limite_tentativas(
            historico, user_input, "Fornecedor"
        )
      resposta_final = _montar_resposta_fallback_agenda(
          res_agenda, tipo_usuario="Fornecedor"
      )
      historico.append({"role": "assistant", "content": resposta_final})
      salvar_atendimento(user_input, resposta_final)
      return resposta_final, novas_tent, False

    if not res_agenda.get("disponivel"):
      estado["horario_pendente"] = None
      novas_tent = tentativas + 1
      if novas_tent >= LIMITE_TENTATIVAS:
        return _finalizar_por_limite_tentativas(
            historico, user_input, "Fornecedor"
        )
      resposta_final = _montar_resposta_fallback_agenda(
          res_agenda, tipo_usuario="Fornecedor"
      )
      historico.append({"role": "assistant", "content": resposta_final})
      salvar_atendimento(user_input, resposta_final)
      return resposta_final, novas_tent, False

    estado["horario_pendente"] = res_agenda["horario_solicitado"]
    exibiu_ui: list[bool] = []
    resposta_final, concluido = confirmar_e_salvar_visita_fornecedor(
        res_agenda["data"],
        res_agenda["horario_solicitado"],
        estado.get("fornecedor_pendente"),
        res_agenda["horarios_livres"],
        callbacks_ui=callbacks_ui,
        estado=uf_ativa,
    )
    if concluido and callbacks_ui and callbacks_ui.get("pedir_placa"):
      _emitir_mensagem_ui_imediata(callbacks_ui, resposta_final)
      exibiu_ui.append(True)
    resposta_limpa = limpar_ansi(resposta_final)
    historico.append({"role": "assistant", "content": resposta_limpa})
    salvar_atendimento(user_input, resposta_limpa)
    if concluido:
      estado["horario_pendente"] = None
      estado["fornecedor_pendente"] = None
      return (None if exibiu_ui else resposta_final), 0, False
    novas_tent = tentativas + 1
    if novas_tent >= LIMITE_TENTATIVAS:
      return _finalizar_por_limite_tentativas(
          historico, user_input, "Fornecedor"
      )
    return resposta_final, novas_tent, False

  if (
      estado.get("data_ativa")
      and estado.get("horario_pendente")
      and estado.get("fornecedor_pendente")
  ):
    livres_atuais = obter_horarios_validos(
        estado["data_ativa"], estado=uf_ativa, tipo_usuario="Fornecedor"
    )
    exibiu_ui: list[bool] = []
    resposta_final, concluido = confirmar_e_salvar_visita_fornecedor(
        estado["data_ativa"],
        estado["horario_pendente"],
        estado["fornecedor_pendente"],
        livres_atuais,
        callbacks_ui=callbacks_ui,
        estado=uf_ativa,
    )
    if concluido and callbacks_ui and callbacks_ui.get("pedir_placa"):
      _emitir_mensagem_ui_imediata(callbacks_ui, resposta_final)
      exibiu_ui.append(True)
    resposta_limpa = limpar_ansi(resposta_final)
    historico.append({"role": "assistant", "content": resposta_limpa})
    salvar_atendimento(user_input, resposta_limpa)
    if concluido:
      estado["horario_pendente"] = None
      estado["fornecedor_pendente"] = None
      return (None if exibiu_ui else resposta_final), 0, False
    novas_tent = tentativas + 1
    if novas_tent >= LIMITE_TENTATIVAS:
      return _finalizar_por_limite_tentativas(
          historico, user_input, "Fornecedor"
      )
    return resposta_final, novas_tent, False

  texto_low = normalizar_texto_busca(user_input)
  palavras_agenda = {
      "horario",
      "horarios",
      "hora",
      "horas",
      "hoje",
      "hj",
      "amanha",
      "vaga",
      "vagas",
      "agenda",
      "agendar",
      "visita",
      "visitar",
      "disponivel",
      "disponibilidade",
      "dia",
      "segunda",
      "terca",
      "quarta",
      "quinta",
      "sexta",
      "sabado",
      "domingo",
  }
  if data_explicita_usuario or any(
      p in re.findall(r"[a-z0-9-]+", texto_low) for p in palavras_agenda
  ):
    res_agenda = tool_verificar_horarios_disponiveis(
        data=data_explicita_usuario or user_input,
        data_padrao=estado["data_ativa"],
        estado=uf_ativa,
        tipo_usuario="Fornecedor",
    )
    estado["data_ativa"] = res_agenda["data"]
    if res_agenda.get("sem_expediente"):
      estado["aguardando_prox_dia"] = True
      estado["data_prox_dia"] = res_agenda.get("proximo_dia_util")
      novas_tent = tentativas + 1
      if novas_tent >= LIMITE_TENTATIVAS:
        return _finalizar_por_limite_tentativas(
            historico, user_input, "Fornecedor"
        )
      resposta_final = _montar_resposta_fallback_agenda(
          res_agenda, tipo_usuario="Fornecedor"
      )
      historico.append({"role": "assistant", "content": resposta_final})
      salvar_atendimento(user_input, resposta_final)
      return resposta_final, novas_tent, False
    resposta_final = _montar_resposta_fallback_agenda(
        res_agenda, tipo_usuario="Fornecedor"
    )
    historico.append({"role": "assistant", "content": resposta_final})
    salvar_atendimento(user_input, resposta_final)
    return resposta_final, tentativas, False

  info_unidade = obter_info_unidade(uf_ativa)
  novas_tent = tentativas + 1
  if novas_tent >= LIMITE_TENTATIVAS:
    return _finalizar_por_limite_tentativas(historico, user_input, "Fornecedor")
  resposta_final = (
      "Para fornecedores, o agendamento online destina-se a visitas"
      " presenciais (informando Nome da Empresa/Nome do Fornecedor, data e"
      " horário). Demais solicitações devem ser tratadas presencialmente na"
      f" {info_unidade['unidade']} ({info_unidade['endereco']})."
  )
  historico.append({"role": "assistant", "content": resposta_final})
  salvar_atendimento(user_input, resposta_final)
  return resposta_final, novas_tent, False


def _concluir_agendamento_fora_tabela(
    servico_desc: str,
    estado: dict,
    uf_ativa: str | None,
    user_input: str,
    historico: list,
    tentativas: int,
    callbacks_ui: dict | None = None,
) -> tuple[str | None, int, bool]:
  srv_presencial = SERVICO_AVALIACAO_PRESENCIAL
  livres_atuais = obter_horarios_validos(estado["data_ativa"], estado=uf_ativa)
  msg_orientacao = _montar_resposta_servico_fora_tabela(
      servico_desc.strip(),
      data_str=estado["data_ativa"],
      horario_str=estado["horario_pendente"],
  )
  _emitir_mensagem_ui_imediata(callbacks_ui, msg_orientacao)

  exibiu_confirmacao_ui: list[bool] = []
  resposta_ag, concluido = confirmar_e_salvar_agendamento(
      estado["data_ativa"],
      estado["horario_pendente"],
      srv_presencial,
      livres_atuais,
      callbacks_ui=callbacks_ui,
      estado=uf_ativa,
      ja_exibiu_confirmacao_ui=exibiu_confirmacao_ui,
  )
  resposta_completa = f"{msg_orientacao}\n\n{limpar_ansi(resposta_ag)}"
  resposta_limpa = limpar_ansi(resposta_completa)
  historico.append({"role": "assistant", "content": resposta_limpa})
  salvar_atendimento(user_input, resposta_limpa)
  if concluido:
    estado["servico_pendente"] = None
    estado["horario_pendente"] = None
    estado["aguardando_avaliacao_presencial"] = False
    estado["servico_desconhecido_pendente"] = None
    return (None if exibiu_confirmacao_ui else resposta_completa), 0, False
  return resposta_ag, tentativas, False


def processar_turno_agente(
    user_input: str,
    historico: list,
    estado: dict,
    tentativas: int,
    estado_uf: str | None = ESTADO_OFICINA,
    callbacks_ui: dict | None = None,
    tipo_usuario: str = "Cliente",
) -> tuple[str | None, int, bool]:
  uf_ativa = normalizar_estado(estado.get("estado_uf", estado_uf))
  perfil_ativo = estado.get("tipo_usuario") or tipo_usuario

  if tentativas >= LIMITE_TENTATIVAS:
    return _finalizar_por_limite_tentativas(historico, user_input, perfil_ativo)

  if normalizar_texto_busca(perfil_ativo) == "fornecedor":
    return _processar_turno_fornecedor(
        user_input=user_input,
        historico=historico,
        estado=estado,
        tentativas=tentativas,
        uf_ativa=uf_ativa,
        callbacks_ui=callbacks_ui,
    )

  if estado.get("aguardando_prox_dia") and estado.get("data_prox_dia"):
    if normalizar_texto_busca(user_input) in [
        "sim",
        "s",
        "ok",
        "pode",
        "claro",
        "quero",
        "com certeza",
        "por favor",
    ]:
      estado["aguardando_prox_dia"] = False
      estado["data_ativa"] = estado["data_prox_dia"]
      res = tool_verificar_horarios_disponiveis(
          data=estado["data_ativa"],
          horario=estado.get("horario_pendente"),
          servico=estado.get("servico_pendente"),
          data_padrao=estado["data_ativa"],
          estado=uf_ativa,
      )
      resposta_final = _montar_resposta_fallback_agenda(res)
      historico.append({"role": "user", "content": user_input})
      historico.append({"role": "assistant", "content": resposta_final})
      salvar_atendimento(user_input, resposta_final)
      if _agenda_sem_horarios_disponiveis(res):
        novas_tent = tentativas + 1
        if novas_tent >= LIMITE_TENTATIVAS:
          return _finalizar_por_limite_tentativas(
              historico, user_input, perfil_ativo
          )
        return resposta_final, novas_tent, False
      return resposta_final, tentativas, False
    estado["aguardando_prox_dia"] = False

  historico.append({"role": "user", "content": user_input})

  placa_no_texto = _extrair_placa_do_texto(user_input)
  if placa_no_texto:
    estado["placa_cancelamento_pendente"] = placa_no_texto

  intencao_cancelamento = _detectou_intencao_cancelamento(user_input)
  if intencao_cancelamento:
    estado["aguardando_cancelamento"] = True
    return _concluir_fluxo_cancelamento(
        placa_inicial=placa_no_texto,
        estado=estado,
        uf_ativa=uf_ativa,
        user_input=user_input,
        historico=historico,
        tentativas=tentativas,
        perfil_ativo=perfil_ativo,
        callbacks_ui=callbacks_ui,
    )

  if estado.get("aguardando_cancelamento") and placa_no_texto:
    return _concluir_fluxo_cancelamento(
        placa_inicial=placa_no_texto,
        estado=estado,
        uf_ativa=uf_ativa,
        user_input=user_input,
        historico=historico,
        tentativas=tentativas,
        perfil_ativo=perfil_ativo,
        callbacks_ui=callbacks_ui,
    )

  data_explicita_usuario = extrair_data_explicita(
      user_input, data_padrao=estado.get("data_ativa")
  )
  if data_explicita_usuario:
    estado["data_ativa"] = data_explicita_usuario

  servico_informado = _extrair_servico_tabela(user_input)
  if servico_informado:
    estado["servico_pendente"] = servico_informado
    estado["aguardando_avaliacao_presencial"] = False
    estado["servico_desconhecido_pendente"] = None

  servico_fora_tabela = False
  if not servico_informado and _possui_indicio_servico_nao_catalogado(
      user_input
  ):
    servico_fora_tabela = True
    estado["servico_desconhecido_pendente"] = user_input.strip()
    estado["aguardando_avaliacao_presencial"] = True

  if (
      servico_fora_tabela
      and estado.get("data_ativa")
      and estado.get("horario_pendente")
  ):
    return _concluir_agendamento_fora_tabela(
        servico_desc=user_input,
        estado=estado,
        uf_ativa=uf_ativa,
        user_input=user_input,
        historico=historico,
        tentativas=tentativas,
        callbacks_ui=callbacks_ui,
    )

  try:
    response = chamar_llm(historico, usar_tools=True)
  except Exception as e:
    erro_msg = f"Erro de conexão com o Ollama: {e}"
    if not callbacks_ui:
      print(f"\n{NEGRITO}{VERMELHO}[🚗 AUTO FÁCIL] {erro_msg}{RESET}\n")
    novas_tent = tentativas + 1
    if novas_tent >= LIMITE_TENTATIVAS:
      return _finalizar_por_limite_tentativas(
          historico, user_input, perfil_ativo
      )
    return erro_msg, novas_tent, False

  msg_llm = response.message

  if (
      estado.get("data_ativa")
      and estado.get("horario_pendente")
      and estado.get("servico_pendente")
      and servico_informado
  ):
    srv_atual = estado["servico_pendente"]
    det = obter_detalhes_servico(srv_atual)
    livres_atuais = obter_horarios_validos(estado["data_ativa"], estado=uf_ativa)
    exibiu_ui: list[bool] = []
    resposta_final, concluido = confirmar_e_salvar_agendamento(
        estado["data_ativa"],
        estado["horario_pendente"],
        srv_atual,
        livres_atuais,
        callbacks_ui=callbacks_ui,
        estado=uf_ativa,
        ja_exibiu_confirmacao_ui=exibiu_ui,
    )
    if det and det.get("preco") is not None and not concluido:
      resposta_final = (
          f"Serviço '{srv_atual}' — Valor: {formatar_moeda_br(det['preco'])} |"
          f" Tempo médio: {det['tempo']}. {limpar_ansi(resposta_final)}"
      )
    resposta_limpa = limpar_ansi(resposta_final)
    historico.append({"role": "assistant", "content": resposta_limpa})
    salvar_atendimento(user_input, resposta_limpa)
    if concluido:
      estado["servico_pendente"] = None
      estado["horario_pendente"] = None
      return (None if exibiu_ui else resposta_final), 0, False
    estado["servico_pendente"] = None
    novas_tent = tentativas + 1
    if novas_tent >= LIMITE_TENTATIVAS:
      return _finalizar_por_limite_tentativas(
          historico, user_input, perfil_ativo
      )
    return resposta_final, novas_tent, False

  if not msg_llm.tool_calls:
    if servico_fora_tabela:
      resposta_final = _montar_resposta_servico_fora_tabela(
          user_input.strip(),
          data_str=estado.get("data_ativa"),
          horario_str=estado.get("horario_pendente"),
      )
      historico.append({"role": "assistant", "content": resposta_final})
      salvar_atendimento(user_input, resposta_final)
      return resposta_final, tentativas, False

    texto_low = normalizar_texto_busca(user_input)
    horario_detectado = normalizar_horario_str(user_input)
    palavras_agenda = {
        "horario",
        "horarios",
        "hora",
        "horas",
        "hoje",
        "hj",
        "amanha",
        "vaga",
        "vagas",
        "agenda",
        "agendar",
        "disponivel",
        "disponibilidade",
        "dia",
    }
    if (
        data_explicita_usuario
        or horario_detectado
        or any(p in texto_low.split() for p in palavras_agenda)
    ):
      res_agenda = tool_verificar_horarios_disponiveis(
          data=data_explicita_usuario or user_input,
          horario=horario_detectado,
          servico=servico_informado,
          data_padrao=estado["data_ativa"],
          estado=uf_ativa,
      )
      estado["data_ativa"] = res_agenda["data"]
      if _agenda_sem_horarios_disponiveis(res_agenda):
        if res_agenda.get("proximo_dia_util"):
          estado["aguardando_prox_dia"] = True
          estado["data_prox_dia"] = res_agenda.get("proximo_dia_util")
        novas_tent = tentativas + 1
        if novas_tent >= LIMITE_TENTATIVAS:
          return _finalizar_por_limite_tentativas(
              historico, user_input, perfil_ativo
          )
        resposta_final = _montar_resposta_fallback_agenda(res_agenda)
        historico.append({"role": "assistant", "content": resposta_final})
        salvar_atendimento(user_input, resposta_final)
        return resposta_final, novas_tent, False
      elif res_agenda.get("horario_solicitado") and not res_agenda.get(
          "disponivel"
      ):
        estado["horario_pendente"] = None
        novas_tent = tentativas + 1
        if novas_tent >= LIMITE_TENTATIVAS:
          return _finalizar_por_limite_tentativas(
              historico, user_input, perfil_ativo
          )
        resposta_final = _montar_resposta_fallback_agenda(res_agenda)
        historico.append({"role": "assistant", "content": resposta_final})
        salvar_atendimento(user_input, resposta_final)
        return resposta_final, novas_tent, False
      elif res_agenda.get("horario_solicitado") and res_agenda.get(
          "disponivel"
      ):
        estado["horario_pendente"] = res_agenda["horario_solicitado"]
        if servico_informado and estado.get("servico_pendente"):
          exibiu_ui: list[bool] = []
          resposta_final, concluido = confirmar_e_salvar_agendamento(
              res_agenda["data"],
              res_agenda["horario_solicitado"],
              estado["servico_pendente"],
              res_agenda["horarios_livres"],
              callbacks_ui=callbacks_ui,
              estado=uf_ativa,
              ja_exibiu_confirmacao_ui=exibiu_ui,
          )
          resposta_limpa = limpar_ansi(resposta_final)
          historico.append({"role": "assistant", "content": resposta_limpa})
          salvar_atendimento(user_input, resposta_limpa)
          if concluido:
            estado["servico_pendente"] = None
            estado["horario_pendente"] = None
            return (None if exibiu_ui else resposta_final), 0, False
          estado["servico_pendente"] = None
          novas_tent = tentativas + 1
          if novas_tent >= LIMITE_TENTATIVAS:
            return _finalizar_por_limite_tentativas(
                historico, user_input, perfil_ativo
            )
          return resposta_final, novas_tent, False
        resposta_final = _montar_resposta_fallback_agenda(res_agenda)
      else:
        resposta_final = _montar_resposta_fallback_agenda(res_agenda)

      historico.append({"role": "assistant", "content": resposta_final})
      salvar_atendimento(user_input, resposta_final)
      return resposta_final, tentativas, False

    resposta_final = (msg_llm.content or "").strip()
    resp_norm = normalizar_texto_busca(resposta_final)
    if (
        estado.get("data_ativa")
        and estado.get("horario_pendente")
        and not estado.get("servico_pendente")
    ):
      dia_sem = _dia_semana_str(estado["data_ativa"])
      rotulo = (
          f"{estado['data_ativa']} ({dia_sem})"
          if dia_sem
          else estado["data_ativa"]
      )
      resposta_final = (
          f"Horário {estado['horario_pendente']} disponível para {rotulo}! "
          "Qual serviço você gostaria de realizar?"
      )
    elif (
        '{"name"' in resposta_final
        or "verificar_horarios_disponiveis" in resposta_final
        or "agendada para realizar" in resp_norm
        or "agendamento confirmado" in resp_norm
    ):
      resposta_final = (
          "Para prosseguir, informe ou confirme a data, o horário e o serviço"
          " desejado para validação humana."
      )
    historico.append({"role": "assistant", "content": resposta_final})
    salvar_atendimento(user_input, resposta_final)
    return resposta_final, tentativas, False

  historico.append(msg_llm)
  pediu_cancelamento = False
  placa_cancelamento = placa_no_texto
  agendamento_pronto = None
  ultimo_res_agenda = None
  ultimo_res_orcamento = None

  for tool in msg_llm.tool_calls:
    nome_fn = tool.function.name
    args = tool.function.arguments
    if isinstance(args, str):
      try:
        args = json.loads(args)
      except Exception:
        args = {}

    if nome_fn == "verificar_horarios_disponiveis":
      data_arg = data_explicita_usuario or args.get("data") or user_input
      horario_arg = normalizar_horario_str(user_input) or args.get("horario")
      servico_arg = servico_informado or (
          _extrair_servico_tabela(args.get("servico"))
          if args.get("servico")
          else None
      )

      res = tool_verificar_horarios_disponiveis(
          data=data_arg,
          horario=horario_arg,
          servico=servico_arg,
          data_padrao=estado["data_ativa"],
          estado=uf_ativa,
      )
      ultimo_res_agenda = res
      estado["data_ativa"] = res["data"]
      if res.get("servico"):
        estado["servico_pendente"] = res["servico"]

      if _agenda_sem_horarios_disponiveis(res):
        if res.get("proximo_dia_util"):
          estado["aguardando_prox_dia"] = True
          estado["data_prox_dia"] = res.get("proximo_dia_util")
        tentativas += 1
      elif (
          res.get("disponivel")
          and estado.get("servico_pendente")
          and servico_informado
          and res.get("horario_solicitado")
      ):
        agendamento_pronto = (
            res["data"],
            res["horario_solicitado"],
            estado["servico_pendente"],
            res["horarios_livres"],
        )
      elif res.get("horario_solicitado") and not res.get("disponivel"):
        estado["horario_pendente"] = None
        tentativas += 1
      elif res.get("horario_solicitado") and res.get("disponivel"):
        estado["horario_solicitado"] = res["horario_solicitado"]
        estado["horario_pendente"] = res["horario_solicitado"]

      historico.append(
          {"role": "tool", "content": json.dumps(res, ensure_ascii=False)}
      )

    elif nome_fn == "consultar_orcamento":
      termo_orc = args.get("servico") or user_input
      res = tool_consultar_orcamento(termo_orc)
      ultimo_res_orcamento = res
      if res.get("encontrado_especifico") and res.get("servicos"):
        estado["servico_pendente"] = res["servicos"][0]["servico"]
      tentativas = 0
      historico.append(
          {"role": "tool", "content": json.dumps(res, ensure_ascii=False)}
      )

    elif nome_fn == "preparar_cancelamento":
      pediu_cancelamento = True
      placa_cancelamento = args.get("placa") or placa_cancelamento
      res = tool_preparar_cancelamento(placa_cancelamento, estado=uf_ativa)
      historico.append(
          {"role": "tool", "content": json.dumps(res, ensure_ascii=False)}
      )

  if tentativas >= LIMITE_TENTATIVAS:
    return _finalizar_por_limite_tentativas(historico, user_input, perfil_ativo)

  if agendamento_pronto:
    dt_ok, hr_ok, srv_ok, livres_ok = agendamento_pronto
    exibiu_ui: list[bool] = []
    resposta_final, concluido = confirmar_e_salvar_agendamento(
        dt_ok,
        hr_ok,
        srv_ok,
        livres_ok,
        callbacks_ui=callbacks_ui,
        estado=uf_ativa,
        ja_exibiu_confirmacao_ui=exibiu_ui,
    )
    resposta_limpa = limpar_ansi(resposta_final)
    historico.append({"role": "assistant", "content": resposta_limpa})
    salvar_atendimento(user_input, resposta_limpa)
    if concluido:
      estado["servico_pendente"] = None
      estado["horario_pendente"] = None
      return (None if exibiu_ui else resposta_final), 0, False
    estado["servico_pendente"] = None
    novas_tent = tentativas + 1
    if novas_tent >= LIMITE_TENTATIVAS:
      return _finalizar_por_limite_tentativas(
          historico, user_input, perfil_ativo
      )
    return resposta_final, novas_tent, False

  if pediu_cancelamento:
    estado["aguardando_cancelamento"] = True
    return _concluir_fluxo_cancelamento(
        placa_inicial=placa_cancelamento,
        estado=estado,
        uf_ativa=uf_ativa,
        user_input=user_input,
        historico=historico,
        tentativas=tentativas,
        perfil_ativo=perfil_ativo,
        callbacks_ui=callbacks_ui,
    )

  if (
      ultimo_res_orcamento
      and ultimo_res_orcamento.get("servico_nao_catalogado")
      and not ultimo_res_orcamento.get("servicos")
  ):
    termo = ultimo_res_orcamento.get("termo_buscado") or user_input.strip()
    if estado.get("data_ativa") and estado.get("horario_pendente"):
      return _concluir_agendamento_fora_tabela(
          servico_desc=termo,
          estado=estado,
          uf_ativa=uf_ativa,
          user_input=user_input,
          historico=historico,
          tentativas=tentativas,
          callbacks_ui=callbacks_ui,
      )

    resposta_final = _montar_resposta_servico_fora_tabela(termo)
    historico.append({"role": "assistant", "content": resposta_final})
    salvar_atendimento(user_input, resposta_final)
    return resposta_final, tentativas, False

  resp_final_llm = chamar_llm(historico, usar_tools=False)
  raw_resp = (resp_final_llm.message.content or "").strip()
  if ultimo_res_agenda:
    resposta_final = _resolver_resposta_agenda_segura(
        ultimo_res_agenda,
        raw_resp,
        tem_servico_solicitado=bool(
            servico_informado or estado.get("servico_pendente")
        ),
    )
    if _agenda_sem_horarios_disponiveis(ultimo_res_agenda):
      novas_tent = tentativas + 1
      if novas_tent >= LIMITE_TENTATIVAS:
        historico.append({"role": "assistant", "content": resposta_final})
        salvar_atendimento(user_input, resposta_final)
        return _finalizar_por_limite_tentativas(
            historico, user_input, perfil_ativo
        )
      historico.append({"role": "assistant", "content": resposta_final})
      salvar_atendimento(user_input, resposta_final)
      return resposta_final, novas_tent, False
  else:
    resposta_final = (
        raw_resp or "Como posso ajudar com o seu agendamento na Auto Fácil?"
    )

  historico.append({"role": "assistant", "content": resposta_final})
  salvar_atendimento(user_input, resposta_final)
  return resposta_final, tentativas, False


# =========================================================================
# DEFINIÇÃO DAS TOOLS PARA O OLLAMA
# =========================================================================
TOOLS_AUTO_FACIL = [
    {
        "type": "function",
        "function": {
            "name": "verificar_horarios_disponiveis",
            "description": (
                "Verifica horários livres na agenda para uma data e valida um"
                " horário ou serviço informado."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "data": {
                        "type": "string",
                        "description": (
                            "Data no formato AAAA-MM-DD, 'hoje', 'amanha' ou"
                            " 'dia 23'"
                        ),
                    },
                    "horario": {
                        "type": "string",
                        "description": (
                            "Horário desejado pelo cliente, ex: 14:00 ou 10:00"
                        ),
                    },
                    "servico": {
                        "type": "string",
                        "description": (
                            "Serviço automotivo desejado, ex: troca de óleo,"
                            " revisão, balanceamento"
                        ),
                    },
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "consultar_orcamento",
            "description": (
                "Consulta valor e tempo médio de um ou mais serviços da oficina."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "servico": {
                        "type": "string",
                        "description": "Nome do serviço a consultar",
                    },
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "preparar_cancelamento",
            "description": (
                "Busca agendamentos existentes pela placa do veículo para"
                " cancelamento."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "placa": {
                        "type": "string",
                        "description": "Placa do veículo, ex: ABC-1234 ou ABC1D23",
                    },
                },
                "required": [],
            },
        },
    },
]
