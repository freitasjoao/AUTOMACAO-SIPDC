# Automação SIPDC — Coleta de Evidências (Streamlit)

Esta automação abre o SIPDC no Chrome, faz login, navega até a consulta de **Eventos Monitorados** (tipo **Transação Financeira**), executa a busca para uma lista de **IDs**, e salva as evidências como screenshots do **widget de resultados** (com rolagem **horizontal** para capturar todo o conteúdo).

A execução é feita via **interface web local (Streamlit)**.

---

## Pré-requisitos

### 1) Acesso ao SIPDC
- VPN / rede corporativa (se aplicável)
- Usuário e senha válidos

### 2) Software
- **Windows**
- **Python 3.10+** (recomendado)
- **Google Chrome** instalado

> Observação sobre o driver do Chrome:
> - Em versões recentes do Selenium (4.6+), o próprio Selenium gerencia o driver automaticamente (Selenium Manager).
> - Se no seu ambiente aparecer erro de `chromedriver` não encontrado, instale/adicione o `chromedriver.exe` compatível com o seu Chrome no `PATH`.

---

## Instalação

No PowerShell, na pasta do projeto:

1) (Opcional, mas recomendado) Criar e ativar um ambiente virtual

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

2) Instalar dependências

```powershell
python -m pip install -r requirements.txt
```

---

## Como executar (Streamlit)

Na pasta do projeto:

```powershell
python -m streamlit run streamlit_app.py ( para rodar este comando é necessario ativar a venv antes, dentro da pasta, execute o comando .venv\scripts\activate.ps1)
```

O Streamlit vai exibir uma URL local, normalmente:
- http://localhost:8501

### Preenchimento na tela

- **Usuário SIPDC**: seu usuário
- **Senha SIPDC**: sua senha (fica apenas na sua máquina)
- **Valor (campo numérico / idade)**: valor usado no filtro numérico
- **IDs**: cole os IDs (um por linha, ou separados por espaço/vírgula) **ou** envie um arquivo `.txt`

Clique em **Executar lote**.

---

## Saída (onde ficam as evidências)

As evidências são salvas em:

- `evidencias/lote_DD-MM-YYYY_HH-MM-SS/`

Dentro de cada lote, existe uma pasta por ID:

- `evidencias/lote_.../evidencia de teste ID <ID>/`

E dentro dela, os screenshots do widget:

- `evidencia_widget_001.png`, `evidencia_widget_002.png`, ...

### Evidências de erro

Se ocorrer algum erro em etapas específicas, a automação também pode salvar:
- screenshots do navegador (viewport) como `evidencia_*_erro.png`
- HTML da página no momento do erro (ex.: `pos_login.html`)

---

## O que a automação faz (visão geral)

1) Abre o SIPDC no Chrome
2) Faz login
3) Se aparecer um modal/confirm com botão **“Sim”**, tenta clicar automaticamente
4) Navega: **Eventos e Dados** → **Consultar Eventos Monitorados**
5) Seleciona o tipo de evento: **Transação Financeira**
6) Para cada ID:
   - Preenche o campo de identificação
   - Marca o filtro (checkbox) e preenche o campo numérico
   - Clica em **Buscar**
   - Captura o widget de resultados em várias imagens, rolando **horizontalmente** até o fim

---

## Troubleshooting

### 1) Streamlit abre mas o botão não faz nada
- Verifique o terminal onde o Streamlit foi iniciado: erros aparecem ali.

### 2) Erro de ChromeDriver / WebDriver
- Atualize o Selenium (`pip install -U selenium`)
- Garanta que o Chrome esteja instalado/atualizado
- Se necessário, instale `chromedriver.exe` compatível e coloque no `PATH`

### 3) A automação não encontra botões/menus
- O SIPDC pode ter mudado IDs/estrutura do HTML.
- Rode novamente e verifique os arquivos `.html` gerados na pasta do lote para diagnosticar.

### 4) Captura incompleta do conteúdo
- A captura é focada no widget e percorre a rolagem **horizontal**. Se o SIPDC mudar o container scrollável interno, pode ser necessário ajustar a detecção de scroll.

---

## Arquivos principais

- `streamlit_app.py`: interface web local
- `captura_tela.py`: automação Selenium (função principal `run_lote`)
- `requirements.txt`: dependências

---

## Segurança / credenciais

- A senha é digitada na interface do Streamlit e usada apenas durante a execução.
- As evidências podem conter dados sensíveis. Trate a pasta `evidencias/` conforme as políticas internas.
