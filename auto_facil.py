"""
👓 1.0 Sobre

Projeto: Agente de IA para Agendamento de Serviços em Oficinas Automotivas 🚗
Nome do Projeto: auto_facil
Autoria: Paulo Sérgio Barreiros Lima

Módulo principal com interface gráfica em CustomTkinter.
"""

from datetime import datetime
import queue
import threading
import customtkinter as ctk
import funcoes_af as mf
from funcoes_af import (
    ESTADO_OFICINA,
    MODELO_IA,
    TABELA_PRECOS,
    formatar_moeda_br,
    limpar_ansi,
    listar_agendamentos,
    listar_visitas_fornecedores,
    normalizar_estado,
    normalizar_texto_busca,
    obter_arquivo_agendamentos,
    obter_arquivo_fornecedores,
    obter_detalhes_servico,
    obter_info_unidade,
    obter_instrucao_sistema,
    obter_sigla_unidade,
    processar_turno_agente,
    salvar_atendimento,
    verificar_senha_master,
)

# =========================================================================
# CONSTANTES VISUAIS PARA CUSTOMTKINTER (MANUTENÇÃO CENTRALIZADA)
# =========================================================================
VERSAO_SISTEMA = "V 1.2"
CARRINHO_VERMELHO = "🚗"

AMARELO = "#FACC15"
VERDE = "#22C55E"
VERMELHO = "#EF4444"
AZUL = "#3B82F6"
CIANO = "#38BDF8"
LARANJA = "#F97316"
ROXO = "#A855F7"
CINZA = "#94A3B8"
CINZA_ESCURO = "#475569"
BRANCO = "#F8FAFC"


def _centralizar_janela(janela, largura: int, altura: int):
  janela.update_idletasks()
  larg_tela = janela.winfo_screenwidth()
  alt_tela = janela.winfo_screenheight()
  pos_x = max(0, (larg_tela - largura) // 2)
  pos_y = max(0, (alt_tela - altura) // 2)
  janela.geometry(f"{largura}x{altura}+{pos_x}+{pos_y}")


class _DialogoConfirmacaoCTk(ctk.CTkToplevel):

  def __init__(self, master, mensagem: str):
    super().__init__(master)
    largura, altura = 450, 210
    self.title(f"{CARRINHO_VERMELHO} Confirmar — Auto Fácil ({VERSAO_SISTEMA})")
    _centralizar_janela(self, largura, altura)
    self.resizable(False, False)
    self.transient(master)
    self.grab_set()
    self.resultado = False

    ctk.CTkLabel(
        self,
        text=mensagem,
        text_color=AMARELO,
        wraplength=400,
        justify="left",
        font=ctk.CTkFont(size=13),
    ).pack(padx=20, pady=(22, 16), fill="x")

    frame_btn = ctk.CTkFrame(self, fg_color="transparent")
    frame_btn.pack(pady=10)

    ctk.CTkButton(
        frame_btn,
        text="Sim (S)",
        width=120,
        fg_color=VERDE,
        hover_color="#16A34A",
        text_color="#052E16",
        command=self._sim,
    ).pack(side="left", padx=10)

    ctk.CTkButton(
        frame_btn,
        text="Não (N)",
        width=120,
        fg_color=VERMELHO,
        hover_color="#DC2626",
        text_color=BRANCO,
        command=self._nao,
    ).pack(side="left", padx=10)

    self.protocol("WM_DELETE_WINDOW", self._nao)

  def _sim(self):
    self.resultado = True
    self.destroy()

  def _nao(self):
    self.resultado = False
    self.destroy()


class _DialogoEntradaCTk(ctk.CTkToplevel):

  def __init__(
      self,
      master,
      mensagem: str,
      placeholder: str = "",
      ocultar_texto: bool = False,
  ):
    super().__init__(master)
    largura, altura = 440, 205
    self.title(f"{CARRINHO_VERMELHO} Informação — Auto Fácil ({VERSAO_SISTEMA})")
    _centralizar_janela(self, largura, altura)
    self.resizable(False, False)
    self.transient(master)
    self.grab_set()
    self.resultado: str | None = None

    ctk.CTkLabel(
        self,
        text=mensagem,
        text_color=AMARELO,
        wraplength=390,
        justify="left",
        font=ctk.CTkFont(size=13),
    ).pack(padx=20, pady=(20, 10), fill="x")

    entry_kwargs = {
        "placeholder_text": placeholder,
        "text_color": AMARELO,
        "width": 290,
    }
    if ocultar_texto:
      entry_kwargs["show"] = "*"

    self.entry = ctk.CTkEntry(self, **entry_kwargs)
    self.entry.pack(pady=6)
    self.entry.focus_set()
    self.entry.bind("<Return>", lambda _e: self._confirmar())

    frame_btn = ctk.CTkFrame(self, fg_color="transparent")
    frame_btn.pack(pady=12)

    ctk.CTkButton(
        frame_btn,
        text="Confirmar",
        width=120,
        fg_color=AZUL,
        hover_color="#2563EB",
        text_color=BRANCO,
        command=self._confirmar,
    ).pack(side="left", padx=8)

    ctk.CTkButton(
        frame_btn,
        text="Cancelar",
        width=110,
        fg_color=CINZA_ESCURO,
        hover_color="#334155",
        text_color=BRANCO,
        command=self._cancelar,
    ).pack(side="left", padx=8)

    self.protocol("WM_DELETE_WINDOW", self._cancelar)

  def _confirmar(self):
    self.resultado = self.entry.get().strip()
    self.destroy()

  def _cancelar(self):
    self.resultado = None
    self.destroy()


class _DialogoEscolhaAgendamentoCTk(ctk.CTkToplevel):

  def __init__(self, master, placa: str, registros: list[dict]):
    super().__init__(master)
    largura, altura = 500, 290
    self.title(
        f"{CARRINHO_VERMELHO} Agendamentos — {placa} ({VERSAO_SISTEMA})"
    )
    _centralizar_janela(self, largura, altura)
    self.transient(master)
    self.grab_set()
    self.indice_escolhido: int | None = None

    ctk.CTkLabel(
        self,
        text=f"Selecione o agendamento da placa {placa} para cancelar:",
        text_color=AMARELO,
        font=ctk.CTkFont(size=13, weight="bold"),
    ).pack(padx=18, pady=(16, 10), anchor="w")

    scroll = ctk.CTkScrollableFrame(self, height=145)
    scroll.pack(padx=18, pady=4, fill="both", expand=True)

    for idx, reg in enumerate(registros):
      texto = (
          f"{idx + 1}) Data: {reg['data']} | Horário: {reg['horario']} | "
          f"Serviço: {reg['servico']}"
      )
      ctk.CTkButton(
          scroll,
          text=texto,
          text_color=AMARELO,
          fg_color=AZUL,
          hover_color="#2563EB",
          anchor="w",
          command=lambda i=idx: self._selecionar(i),
      ).pack(pady=4, fill="x")

    ctk.CTkButton(
        self,
        text="Abortar",
        fg_color=CINZA_ESCURO,
        hover_color="#334155",
        text_color=BRANCO,
        command=self._abortar,
    ).pack(pady=10)

    self.protocol("WM_DELETE_WINDOW", self._abortar)

  def _selecionar(self, i: int):
    self.indice_escolhido = i
    self.destroy()

  def _abortar(self):
    self.indice_escolhido = None
    self.destroy()


class AppAutoFacil(ctk.CTk):

  def __init__(self, estado_uf: str | None = ESTADO_OFICINA):
    super().__init__()
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("blue")

    self.title(
        f"{CARRINHO_VERMELHO} AUTO FÁCIL {VERSAO_SISTEMA} — Atendimento"
        f" Inteligente ({MODELO_IA})"
    )
    self.geometry("1120x700")
    self.minsize(900, 560)
    self.after(10, self._maximizar_janela)

    self.estado_uf = normalizar_estado(estado_uf)
    self.tipo_usuario = "Cliente"
    self.tentativas = 0
    self.max_tentativas = 3
    self.ocupado = False
    self.agendamentos_desbloqueados = False
    self._fila_ui: queue.Queue = queue.Queue()
    self._widgets_carrinho_chat: list[ctk.CTkLabel] = []

    self.estado = {
        "data_ativa": datetime.now().strftime("%Y-%m-%d"),
        "horario_pendente": None,
        "servico_pendente": None,
        "fornecedor_pendente": None,
        "aguardando_prox_dia": False,
        "data_prox_dia": None,
        "aguardando_cancelamento": False,
        "placa_cancelamento_pendente": None,
        "estado_uf": self.estado_uf,
        "tipo_usuario": self.tipo_usuario,
    }
    self.historico = [
        {
            "role": "system",
            "content": obter_instrucao_sistema(
                self.tipo_usuario, estado=self.estado_uf
            ),
        }
    ]

    self._montar_layout()
    self._configurar_tags_chat()
    self._atualizar_status_barra()
    self._atualizar_lista_agendamentos()
    self._inserir_boas_vindas()
    self.after(80, self._processar_fila_ui)

  def _maximizar_janela(self):
    try:
      self.state("zoomed")
    except Exception:
      try:
        self.attributes("-zoomed", True)
      except Exception:
        pass

  def _configurar_tags_chat(self):
    tb = self.chat_box._textbox
    tb.tag_config("amarelo", foreground=AMARELO)
    tb.tag_config("verde", foreground=VERDE)
    tb.tag_config("vermelho", foreground=VERMELHO)
    tb.tag_config("azul", foreground=AZUL)
    tb.tag_config("ciano", foreground=CIANO)
    tb.tag_config("cinza", foreground=CINZA)

  def _montar_layout(self):
    self.grid_columnconfigure(0, weight=3)
    self.grid_columnconfigure(1, weight=1)
    self.grid_rowconfigure(1, weight=1)

    # Barra superior
    topo = ctk.CTkFrame(self, corner_radius=10)
    topo.grid(
        row=0, column=0, columnspan=2, padx=14, pady=(12, 8), sticky="ew"
    )
    topo.grid_columnconfigure(1, weight=1)

    titulo_frame = ctk.CTkFrame(topo, fg_color="transparent")
    titulo_frame.grid(row=0, column=0, padx=14, pady=10, sticky="w")

    # Carrinho do título aumentado em ~70% em relação ao tamanho base (20 -> 34)
    ctk.CTkLabel(
        titulo_frame,
        text=CARRINHO_VERMELHO,
        font=ctk.CTkFont(size=34, weight="bold"),
    ).pack(side="left", padx=(0, 8))

    ctk.CTkLabel(
        titulo_frame,
        text="AUTO FÁCIL",
        text_color=AMARELO,
        font=ctk.CTkFont(size=20, weight="bold"),
    ).pack(side="left")

    # Status com número da tentativa atual colorido (1=verde, 2=amarelo, 3=vermelho)
    status_frame = ctk.CTkFrame(topo, fg_color="transparent")
    status_frame.grid(row=0, column=1, padx=8, pady=10)

    self.lbl_status_prefixo = ctk.CTkLabel(
        status_frame,
        text="",
        font=ctk.CTkFont(size=12),
        text_color=AMARELO,
    )
    self.lbl_status_prefixo.pack(side="left")

    self.lbl_tentativa_num = ctk.CTkLabel(
        status_frame,
        text="1",
        font=ctk.CTkFont(size=13, weight="bold"),
        text_color=VERDE,
    )
    self.lbl_tentativa_num.pack(side="left")

    self.lbl_status_sufixo = ctk.CTkLabel(
        status_frame,
        text=f"/{self.max_tentativas}",
        font=ctk.CTkFont(size=12),
        text_color=AMARELO,
    )
    self.lbl_status_sufixo.pack(side="left")

    self.perfil_var = ctk.StringVar(value="Cliente")
    self.seg_perfil = ctk.CTkSegmentedButton(
        topo,
        values=["Cliente", "Fornecedor"],
        variable=self.perfil_var,
        text_color=AMARELO,
        command=self._alterar_perfil,
    )
    self.seg_perfil.grid(row=0, column=2, padx=8, pady=10)

    sigla = obter_sigla_unidade(self.estado_uf)
    self.uf_var = ctk.StringVar(value=sigla)
    self.menu_uf = ctk.CTkOptionMenu(
        topo,
        values=["SC", "SP", "RJ", "MG", "PR", "RS", "BR"],
        variable=self.uf_var,
        text_color=AMARELO,
        fg_color=AZUL,
        button_color="#2563EB",
        width=80,
        command=self._alterar_uf,
    )
    self.menu_uf.grid(row=0, column=3, padx=(4, 14), pady=10)

    # Área principal esquerda: Chat + entrada
    painel_esq = ctk.CTkFrame(self, fg_color="transparent")
    painel_esq.grid(row=1, column=0, padx=(14, 7), pady=4, sticky="nsew")
    painel_esq.grid_columnconfigure(0, weight=1)
    painel_esq.grid_rowconfigure(0, weight=1)

    self.chat_box = ctk.CTkTextbox(
        painel_esq,
        font=ctk.CTkFont(size=13),
        text_color=AMARELO,
        wrap="word",
        state="disabled",
        corner_radius=10,
    )
    self.chat_box.grid(row=0, column=0, columnspan=2, sticky="nsew")

    # Selo central exibido apenas durante processamento em andamento
    self.lbl_processando = ctk.CTkLabel(
        painel_esq,
        text="Aguarde processamento...",
        text_color=AMARELO,
        fg_color="#1E293B",
        corner_radius=8,
        font=ctk.CTkFont(size=14, weight="bold"),
        padx=22,
        pady=10,
    )

    self.entrada_msg = ctk.CTkEntry(
        painel_esq,
        placeholder_text=(
            "Digite sua mensagem (ex: Tem horario para hj, 10hs, freios...)"
        ),
        text_color=AMARELO,
        height=40,
        font=ctk.CTkFont(size=13),
    )
    self.entrada_msg.grid(row=1, column=0, padx=(0, 8), pady=(10, 8), sticky="ew")
    self.entrada_msg.bind("<Return>", lambda _e: self._enviar_mensagem())

    self.btn_enviar = ctk.CTkButton(
        painel_esq,
        text="Enviar",
        width=110,
        height=40,
        fg_color=AZUL,
        hover_color="#2563EB",
        text_color=AMARELO,
        font=ctk.CTkFont(size=13, weight="bold"),
        command=self._enviar_mensagem,
    )
    self.btn_enviar.grid(row=1, column=1, pady=(10, 8))

    # Painel lateral direito: Orçamentos e Agendamentos (modo Cliente)
    self.abas_laterais = ctk.CTkTabview(
        self, corner_radius=10, command=self._ao_trocar_aba_lateral
    )
    self.abas_laterais.grid(
        row=1, column=1, padx=(7, 14), pady=(4, 12), sticky="nsew"
    )
    aba_orc = self.abas_laterais.add("Orçamentos")
    aba_ag = self.abas_laterais.add("Agendamentos")

    # Aba Orçamentos (tabela única compartilhada por todas as unidades)
    aba_orc.grid_columnconfigure(0, weight=1)
    aba_orc.grid_rowconfigure(2, weight=1)

    servicos_ordenados = sorted(TABELA_PRECOS.keys())
    self.combo_servico = ctk.CTkComboBox(
        aba_orc,
        values=servicos_ordenados,
        text_color=AMARELO,
        command=self._exibir_orcamento_rapido,
    )
    self.combo_servico.set(servicos_ordenados[0] if servicos_ordenados else "")
    self.combo_servico.grid(row=0, column=0, padx=8, pady=(8, 6), sticky="ew")

    ctk.CTkButton(
        aba_orc,
        text="Consultar Valor e Tempo",
        fg_color=AZUL,
        hover_color="#2563EB",
        text_color=AMARELO,
        command=lambda: self._exibir_orcamento_rapido(self.combo_servico.get()),
    ).grid(row=1, column=0, padx=8, pady=(0, 8), sticky="ew")

    self.txt_orcamento = ctk.CTkTextbox(
        aba_orc,
        wrap="word",
        state="disabled",
        text_color=AMARELO,
        font=ctk.CTkFont(size=12),
    )
    self.txt_orcamento.grid(row=2, column=0, padx=8, pady=(0, 8), sticky="nsew")
    self._exibir_orcamento_rapido(self.combo_servico.get())

    # Aba Agendamentos (modo Cliente — protegida por senha master por sessão)
    aba_ag.grid_columnconfigure(0, weight=1)
    aba_ag.grid_rowconfigure(1, weight=1)

    self.btn_acao_ag_cliente = ctk.CTkButton(
        aba_ag,
        text="🔒 Desbloquear Agendamentos",
        fg_color=AZUL,
        hover_color="#2563EB",
        text_color=AMARELO,
        command=self._acao_visualizar_agendamentos,
    )
    self.btn_acao_ag_cliente.grid(
        row=0, column=0, padx=8, pady=(8, 8), sticky="ew"
    )

    self.txt_agendamentos = ctk.CTkTextbox(
        aba_ag,
        wrap="word",
        state="disabled",
        text_color=AMARELO,
        font=ctk.CTkFont(size=12),
    )
    self.txt_agendamentos.grid(
        row=1, column=0, padx=8, pady=(0, 8), sticky="nsew"
    )

    # Painel lateral direito exclusivo para Fornecedor (também protegido por senha master)
    self.painel_fornecedor = ctk.CTkFrame(self, corner_radius=10)
    self.painel_fornecedor.grid_columnconfigure(0, weight=1)
    self.painel_fornecedor.grid_rowconfigure(2, weight=1)

    ctk.CTkLabel(
        self.painel_fornecedor,
        text="Agendamentos de Fornecedores",
        text_color=AMARELO,
        font=ctk.CTkFont(size=14, weight="bold"),
    ).grid(row=0, column=0, padx=10, pady=(12, 6), sticky="w")

    self.btn_acao_ag_forn = ctk.CTkButton(
        self.painel_fornecedor,
        text="🔒 Desbloquear Agendamentos",
        fg_color=AZUL,
        hover_color="#2563EB",
        text_color=AMARELO,
        command=self._acao_visualizar_agendamentos,
    )
    self.btn_acao_ag_forn.grid(
        row=1, column=0, padx=10, pady=(0, 8), sticky="ew"
    )

    self.txt_fornecedores = ctk.CTkTextbox(
        self.painel_fornecedor,
        wrap="word",
        state="disabled",
        text_color=AMARELO,
        font=ctk.CTkFont(size=12),
    )
    self.txt_fornecedores.grid(
        row=2, column=0, padx=10, pady=(0, 10), sticky="nsew"
    )

  def _solicitar_desbloqueio_agendamentos(self) -> bool:
    if self.agendamentos_desbloqueados:
      return True
    dlg = self._abrir_modal(
        lambda: _DialogoEntradaCTk(
            self,
            "Informe a senha master para visualizar os agendamentos:",
            placeholder="Senha master",
            ocultar_texto=True,
        )
    )
    if dlg.resultado is None:
      return False
    if verificar_senha_master(dlg.resultado):
      self.agendamentos_desbloqueados = True
      self._inserir_sistema(
          "Acesso aos agendamentos desbloqueado para esta sessão.",
          cor_tag="verde",
      )
      return True
    self._inserir_sistema(
        "Senha master incorreta. Conteúdo dos agendamentos indisponível por"
        " segurança.",
        cor_tag="vermelho",
    )
    return False

  def _ao_trocar_aba_lateral(self):
    if self.abas_laterais.get() == "Agendamentos":
      if not self.agendamentos_desbloqueados:
        self._solicitar_desbloqueio_agendamentos()
      self._atualizar_lista_agendamentos()

  def _acao_visualizar_agendamentos(self):
    if not self.agendamentos_desbloqueados:
      self._solicitar_desbloqueio_agendamentos()
    self._atualizar_lista_agendamentos()

  def _mostrar_processando(self):
    self.lbl_processando.place(relx=0.5, rely=0.5, anchor="center")
    self.lbl_processando.lift()

  def _ocultar_processando(self):
    self.lbl_processando.place_forget()

  def _sincronizar_painel_lateral_perfil(self):
    if normalizar_texto_busca(self.tipo_usuario) == "fornecedor":
      self.abas_laterais.grid_remove()
      self.painel_fornecedor.grid(
          row=1, column=1, padx=(7, 14), pady=(4, 12), sticky="nsew"
      )
      self.entrada_msg.configure(
          placeholder_text=(
              "Digite data e horário da visita (ex: próxima quarta-feira,"
              " 11hs)..."
          )
      )
    else:
      self.painel_fornecedor.grid_remove()
      self.abas_laterais.grid(
          row=1, column=1, padx=(7, 14), pady=(4, 12), sticky="nsew"
      )
      self.entrada_msg.configure(
          placeholder_text=(
              "Digite sua mensagem (ex: Tem horario para hj, 10hs, freios...)"
          )
      )

  def _exibir_orcamento_rapido(self, nome_servico: str):
    info_unidade = obter_info_unidade(self.estado_uf)
    det = obter_detalhes_servico(nome_servico)
    self.txt_orcamento.configure(state="normal")
    self.txt_orcamento.delete("1.0", "end")
    self.txt_orcamento.insert(
        "end",
        f"Unidade: {info_unidade['unidade']} ({info_unidade['uf']})\n"
        f"WhatsApp: {info_unidade['WhatsApp']}\n"
        f"Tabela única de serviços (todas as lojas)\n"
        + ("-" * 32)
        + "\n\n",
    )
    if det:
      valor_txt = (
          formatar_moeda_br(det["preco"])
          if det.get("preco") is not None
          else "A definir na avaliação presencial"
      )
      tempo_linha = (
          f"Tempo médio: {det['tempo']}\n\n" if det.get("tempo") else "\n"
      )
      self.txt_orcamento.insert(
          "end",
          f"Serviço: {nome_servico}\n"
          f"Valor: {valor_txt}\n"
          f"{tempo_linha}"
          "Dica: você pode digitar o nome do serviço no chat após escolher data"
          " e horário.",
      )
    else:
      self.txt_orcamento.insert("end", "Selecione ou digite um serviço válido.")
    self.txt_orcamento.configure(state="disabled")

  def _atualizar_lista_agendamentos(self):
    rotulo_btn = (
        "Atualizar Lista"
        if self.agendamentos_desbloqueados
        else "🔒 Desbloquear Agendamentos"
    )
    self.btn_acao_ag_cliente.configure(text=rotulo_btn)
    self.btn_acao_ag_forn.configure(text=rotulo_btn)

    if normalizar_texto_busca(self.tipo_usuario) == "fornecedor":
      arquivo_forn = obter_arquivo_fornecedores(self.estado_uf)
      self.txt_fornecedores.configure(state="normal")
      self.txt_fornecedores.delete("1.0", "end")
      self.txt_fornecedores.insert("end", f"Arquivo: {arquivo_forn}\n")
      self.txt_fornecedores.insert("end", "-" * 32 + "\n\n")

      if not self.agendamentos_desbloqueados:
        self.txt_fornecedores.insert(
            "end",
            "🔒 Conteúdo indisponível por questões de segurança.\n\n"
            "Clique em 'Desbloquear Agendamentos' e informe a senha master"
            " para exibir os registros.",
        )
        self.txt_fornecedores.configure(state="disabled")
        return

      visitas = listar_visitas_fornecedores(estado=self.estado_uf)
      if not visitas:
        self.txt_fornecedores.insert(
            "end", "Nenhuma visita de fornecedor agendada."
        )
      else:
        for idx, v in enumerate(visitas, start=1):
          self.txt_fornecedores.insert(
              "end",
              f"{idx}) Nome da Empresa/Nome do Fornecedor:"
              f" {v['fornecedor'] or '-'}\n"
              f"   Data: {v['data']} às {v['horario']}hs\n\n",
          )
      self.txt_fornecedores.configure(state="disabled")
      return

    arquivo_atual = obter_arquivo_agendamentos(self.estado_uf)
    self.txt_agendamentos.configure(state="normal")
    self.txt_agendamentos.delete("1.0", "end")
    self.txt_agendamentos.insert("end", f"Arquivo: {arquivo_atual}\n")
    self.txt_agendamentos.insert("end", "-" * 32 + "\n\n")

    if not self.agendamentos_desbloqueados:
      self.txt_agendamentos.insert(
          "end",
          "🔒 Conteúdo indisponível por questões de segurança.\n\n"
          "Clique em 'Desbloquear Agendamentos' e informe a senha master"
          " para exibir os registros.",
      )
      self.txt_agendamentos.configure(state="disabled")
      return

    registros = listar_agendamentos(estado=self.estado_uf)
    if not registros:
      self.txt_agendamentos.insert("end", "Nenhum agendamento registrado.")
    else:
      for idx, r in enumerate(registros, start=1):
        det_srv = obter_detalhes_servico(r["servico"])
        valor_linha = ""
        if det_srv and det_srv.get("preco") is not None:
          valor_linha = f"   Valor: {formatar_moeda_br(det_srv['preco'])}\n"
        self.txt_agendamentos.insert(
            "end",
            f"{idx}) {r['data']} às {r['horario']}hs\n"
            f"   Serviço: {r['servico']}\n"
            f"{valor_linha}"
            f"   Placa: {r['placa'] or '-'}\n\n",
        )
    self.txt_agendamentos.configure(state="disabled")

  def _cor_tentativa_atual(self, tent_exibida: int) -> str:
    if tent_exibida <= 1:
      return VERDE
    if tent_exibida == 2:
      return AMARELO
    return VERMELHO

  def _atualizar_status_barra(self):
    tent_exibida = min(self.tentativas + 1, self.max_tentativas)
    sigla = obter_sigla_unidade(self.estado_uf)
    if normalizar_texto_busca(self.tipo_usuario) == "fornecedor":
      arquivo_atual = obter_arquivo_fornecedores(self.estado_uf)
    else:
      arquivo_atual = obter_arquivo_agendamentos(self.estado_uf)
    self.lbl_status_prefixo.configure(
        text=f"UF: {sigla} ({arquivo_atual}) | Tentativa: "
    )
    self.lbl_tentativa_num.configure(
        text=str(tent_exibida),
        text_color=self._cor_tentativa_atual(tent_exibida),
    )
    self.lbl_status_sufixo.configure(text=f"/{self.max_tentativas}")

  def _inferir_cor_tag(self, texto: str) -> str:
    low = normalizar_texto_busca(texto)
    if any(
        termo in low
        for termo in (
            "erro",
            "invalida",
            "inválida",
            "incorreta",
            "indisponivel",
            "indisponível",
            "fechada",
            "feriado",
            "nao ha",
            "não há",
            "nao esta disponivel",
            "não está disponível",
            "nao e aceito",
            "não é aceito",
            "limite de tentativas",
            "abortado",
            "nao encontrei",
            "não encontrei",
        )
    ):
      return "vermelho"
    if any(
        termo in low
        for termo in (
            "confirmado com sucesso",
            "confirmada com sucesso",
            "cancelado com sucesso",
            "cancelada com sucesso",
            "desbloqueado",
            "disponivel para",
            "disponível para",
            "agradecemos",
            "ate logo",
        )
    ):
      return "verde"
    return "amarelo"

  def _inserir_carrinho_ampliado(self, tb):
    lbl_car = ctk.CTkLabel(
        tb,
        text=CARRINHO_VERMELHO,
        font=ctk.CTkFont(size=20),
        height=18,
        fg_color="transparent",
    )
    self._widgets_carrinho_chat.append(lbl_car)
    tb.window_create("end", window=lbl_car, align="baseline", pady=1)

  def _inserir_segmentos_com_carrinho(self, segmentos: list[tuple[str, str]]):
    """Insere '[<carrinho 50% maior> AUTO FÁCIL] ' mantendo o texto em tamanho normal."""
    tb = self.chat_box._textbox
    self.chat_box.configure(state="normal")
    tb.insert("end", "[", "amarelo")
    self._inserir_carrinho_ampliado(tb)
    tb.insert("end", " AUTO FÁCIL] ", "amarelo")
    for trecho, tag in segmentos:
      tb.insert("end", trecho, tag)
    tb.insert("end", "\n\n", "amarelo")
    self.chat_box.configure(state="disabled")
    self.chat_box.see("end")

  def _inserir_boas_vindas(self):
    self._inserir_segmentos_com_carrinho([
        ("Atendente pronto! ", "amarelo"),
        ("Digite sua solicitação ou 'sair' para encerrar.", "verde"),
    ])

  def _inserir_texto(self, texto: str, cor_tag: str = "amarelo"):
    tb = self.chat_box._textbox
    self.chat_box.configure(state="normal")
    pos = 0
    while True:
      idx = texto.find(CARRINHO_VERMELHO, pos)
      if idx == -1:
        tb.insert("end", texto[pos:], cor_tag)
        break
      if idx > pos:
        tb.insert("end", texto[pos:idx], cor_tag)
      self._inserir_carrinho_ampliado(tb)
      pos = idx + len(CARRINHO_VERMELHO)
    tb.insert("end", "\n\n", cor_tag)
    self.chat_box.configure(state="disabled")
    self.chat_box.see("end")

  def _inserir_sistema(self, msg: str, cor_tag: str | None = None):
    tag = cor_tag or self._inferir_cor_tag(msg)
    self._inserir_segmentos_com_carrinho([(msg, tag)])

  def _alterar_perfil(self, novo_perfil: str):
    self.tipo_usuario = novo_perfil
    self.estado["tipo_usuario"] = novo_perfil
    self.estado["servico_pendente"] = None
    self.estado["fornecedor_pendente"] = None
    self.estado["aguardando_cancelamento"] = False
    self.estado["placa_cancelamento_pendente"] = None
    self.historico[0] = {
        "role": "system",
        "content": obter_instrucao_sistema(
            self.tipo_usuario, estado=self.estado_uf
        ),
    }
    self._sincronizar_painel_lateral_perfil()
    self._atualizar_status_barra()
    if normalizar_texto_busca(novo_perfil) == "fornecedor":
      if not self.agendamentos_desbloqueados:
        self._solicitar_desbloqueio_agendamentos()
      self._atualizar_lista_agendamentos()
      self._inserir_sistema(
          "Perfil alterado para Fornecedor. Agendamento focado em visita"
          " presencial (Nome da Empresa/Nome do Fornecedor, data e horário);"
          " demais solicitações devem ser tratadas presencialmente.",
          cor_tag="amarelo",
      )
    else:
      self._atualizar_lista_agendamentos()
      self._inserir_sistema(
          f"Perfil alterado para {novo_perfil}.", cor_tag="amarelo"
      )

  def _alterar_uf(self, nova_uf: str):
    self.estado_uf = normalizar_estado(nova_uf)
    self.estado["estado_uf"] = self.estado_uf
    info_unidade = obter_info_unidade(self.estado_uf)
    self.historico[0] = {
        "role": "system",
        "content": obter_instrucao_sistema(
            self.tipo_usuario, estado=self.estado_uf
        ),
    }
    self.historico.append({
        "role": "system",
        "content": (
            f"O estado foi alterado para {info_unidade['uf']}. Esse estado"
            f" define tanto os feriados aplicáveis quanto a unidade física da"
            f" oficina: {info_unidade['unidade']} — Endereço:"
            f" {info_unidade['endereco']} — WhatsApp:"
            f" {info_unidade['WhatsApp']} — Agenda:"
            f" {info_unidade['arquivo_agendamentos']} — Fornecedores:"
            f" {info_unidade['arquivo_fornecedores']}."
        ),
    })
    self._atualizar_status_barra()
    self._atualizar_lista_agendamentos()
    self._exibir_orcamento_rapido(self.combo_servico.get())
    self._inserir_sistema(
        f"Estado alterado para {info_unidade['uf']} (feriados e unidade física):"
        f" {info_unidade['unidade']} — {info_unidade['endereco']} | WhatsApp:"
        f" {info_unidade['WhatsApp']} | Agenda:"
        f" {info_unidade['arquivo_agendamentos']} | Fornecedores:"
        f" {info_unidade['arquivo_fornecedores']}.",
        cor_tag="amarelo",
    )

  def _chamar_na_ui_e_aguardar(self, fn_dialogo):
    evento = threading.Event()
    caixa = {"valor": None}

    def _exec():
      self._ocultar_processando()
      try:
        caixa["valor"] = fn_dialogo()
      finally:
        if self.ocupado:
          self._mostrar_processando()
        evento.set()

    self._fila_ui.put(_exec)
    evento.wait()
    return caixa["valor"]

  def _abrir_modal(self, construtor_dialogo):
    dlg = construtor_dialogo()
    self.wait_window(dlg)
    return dlg

  def _pedir_confirmacao_ui(self, mensagem: str) -> bool:
    def _run():
      dlg = self._abrir_modal(lambda: _DialogoConfirmacaoCTk(self, mensagem))
      return bool(dlg.resultado)

    return bool(self._chamar_na_ui_e_aguardar(_run))

  def _pedir_placa_ui(self, mensagem: str) -> str | None:
    placeholder_txt = (
        "Ex: Nome da Empresa/Nome do Fornecedor"
        if normalizar_texto_busca(self.tipo_usuario) == "fornecedor"
        else "Ex: ABC-1234 ou ABC1D23"
    )

    def _run():
      dlg = self._abrir_modal(
          lambda: _DialogoEntradaCTk(
              self, mensagem, placeholder=placeholder_txt
          )
      )
      return dlg.resultado

    return self._chamar_na_ui_e_aguardar(_run)

  def _escolher_agendamento_ui(
      self, placa: str, registros: list[dict]
  ) -> int | None:
    def _run():
      dlg = self._abrir_modal(
          lambda: _DialogoEscolhaAgendamentoCTk(self, placa, registros)
      )
      return dlg.indice_escolhido

    return self._chamar_na_ui_e_aguardar(_run)

  def _notificar_erro_ui(self, mensagem: str):
    self._fila_ui.put(
        lambda: self._inserir_sistema(mensagem, cor_tag="vermelho")
    )

  def _notificar_mensagem_ui(self, mensagem: str):
    def _run():
      texto_limpo = limpar_ansi(mensagem).strip()
      if not texto_limpo:
        return
      tag = self._inferir_cor_tag(texto_limpo)
      self._inserir_sistema(f"Assistente: {texto_limpo}", cor_tag=tag)
      self._atualizar_lista_agendamentos()

    evento = threading.Event()

    def _exec_sync():
      try:
        _run()
      finally:
        evento.set()

    self._fila_ui.put(_exec_sync)
    evento.wait()

  def _processar_fila_ui(self):
    while not self._fila_ui.empty():
      callback = self._fila_ui.get_nowait()
      callback()
    self.after(80, self._processar_fila_ui)

  def _encerrar_atendimento_ui(self, entrada_log: str):
    msg_saida = f"Agradecemos o contato, {self.tipo_usuario}. Até logo!"
    salvar_atendimento(entrada_log, msg_saida)
    self._inserir_sistema(msg_saida, cor_tag="verde")
    self.entrada_msg.configure(state="disabled")
    self.btn_enviar.configure(state="disabled", text="Encerrando")
    self.after(4000, self.destroy)

  def _enviar_mensagem(self):
    if self.ocupado:
      return
    texto = self.entrada_msg.get().strip()
    if not texto:
      return

    self.entrada_msg.delete(0, "end")
    self._inserir_texto(f"{self.tipo_usuario}: {texto}", cor_tag="amarelo")

    if normalizar_texto_busca(texto) == "sair":
      self._encerrar_atendimento_ui(texto)
      return

    self.ocupado = True
    self.btn_enviar.configure(state="disabled", text="Aguarde...")
    self._mostrar_processando()
    threading.Thread(
        target=self._executar_turno_thread, args=(texto,), daemon=True
    ).start()

  def _executar_turno_thread(self, texto: str):
    callbacks = {
        "pedir_confirmacao": self._pedir_confirmacao_ui,
        "pedir_placa": self._pedir_placa_ui,
        "escolher_agendamento": self._escolher_agendamento_ui,
        "notificar_erro": self._notificar_erro_ui,
        "notificar_mensagem": self._notificar_mensagem_ui,
    }
    resp, novas_tentativas, _ = processar_turno_agente(
        texto,
        self.historico,
        self.estado,
        self.tentativas,
        estado_uf=self.estado_uf,
        callbacks_ui=callbacks,
        tipo_usuario=self.tipo_usuario,
    )
    self.tentativas = novas_tentativas

    def _finalizar_ui():
      self._ocultar_processando()
      self._atualizar_status_barra()
      self._atualizar_lista_agendamentos()
      if resp:
        texto_resp = limpar_ansi(resp)
        tag_resp = self._inferir_cor_tag(texto_resp)
        self._inserir_sistema(f"Assistente: {texto_resp}", cor_tag=tag_resp)
      if self.tentativas >= self.max_tentativas:
        self.historico.clear()
        self._encerrar_atendimento_ui(texto)
      else:
        self.ocupado = False
        self.btn_enviar.configure(state="normal", text="Enviar")
        self.entrada_msg.focus_set()

    self._fila_ui.put(_finalizar_ui)


if __name__ == "__main__":
  if getattr(mf, "NEGRITO", None) is not None:
    app = AppAutoFacil(estado_uf=ESTADO_OFICINA)
    app.mainloop()
