# EcoStock v11.2

> Sistema web de gestão completa de estoque com controle de validade, auditoria, alertas automáticos e notificações por e-mail.

---

## Índice

- [Visão Geral](#visão-geral)
- [Principais Recursos](#principais-recursos)
- [Tecnologias](#tecnologias)
- [Estrutura do Projeto](#estrutura-do-projeto)
- [Instalação](#instalação)
- [Configuração](#configuração)
- [Execução](#execução)
- [Perfis de Usuário](#perfis-de-usuário)
- [Scripts BAT](#scripts-bat)
- [API](#api)
- [Banco de Dados](#banco-de-dados)
- [Segurança](#segurança)
- [Deploy em Produção](#deploy-em-produção)
- [Troubleshooting](#troubleshooting)
- [Changelog](#changelog)
- [Roadmap](#roadmap)

---

## Visão Geral

O **EcoStock** é um sistema web modular para gerenciamento de estoque corporativo. Desenvolvido com foco em rastreabilidade, segurança e automação de alertas, oferece controle completo sobre produtos, validades, movimentações e usuários.

A versão **v11.2** consolida melhorias em autenticação via token, alertas automáticos, notificações por e-mail e estabilidade geral.

---

## Principais Recursos

| Módulo | Funcionalidades |
|--------|----------------|
| **Estoque** | Cadastro, entrada, saída, ajustes, histórico por lote |
| **Validade** | Alertas preventivos, relatórios e monitoramento automático |
| **Usuários** | Login autenticado, perfis, controle de permissões e sessões |
| **Auditoria** | Registro de login, logout, alterações, exclusões e movimentações |
| **Notificações** | Alertas via dashboard e e-mail (SMTP), controle de disparos |
| **Dashboard** | Indicadores em tempo real: estoque crítico, vencimentos, estatísticas |
| **Relatórios** | Estoque geral, validade, movimentações, auditoria e usuários |

---

## Tecnologias

| Tecnologia | Finalidade |
|------------|-----------|
| Python 3.11+ | Backend principal |
| Flask / FastAPI | Framework web e API |
| SQLite / MySQL / PostgreSQL | Banco de dados |
| HTML + CSS + Bootstrap | Interface responsiva |
| JWT / Token | Autenticação de sessões |
| SMTP | Envio de notificações por e-mail |

---

## Estrutura do Projeto

```
EcoStock_v11_2/
│
├── app/
│   ├── api/
│   │   ├── auth.py          # Autenticação e sessões
│   │   ├── inventory.py     # Produtos e movimentações
│   │   ├── dashboard.py     # Indicadores e painel
│   │   ├── reports.py       # Relatórios e exportações
│   │   ├── notify.py        # Alertas e e-mails
│   │   ├── users.py         # Usuários e permissões
│   │   └── audit.py         # Auditoria e logs
│   │
│   ├── templates/           # Templates HTML
│   ├── static/              # Arquivos estáticos (CSS, JS)
│   └── models/              # Modelos de dados
│
├── scripts/                 # Scripts utilitários
├── backups/                 # Backups do banco
├── logs/                    # Logs de sistema
├── requirements.txt
├── schema.sql
├── run.py
└── *.bat                    # Scripts de automação Windows
```

---

## Instalação

### Requisitos

- Windows 10 ou superior
- Python 3.11+
- Permissão administrativa

### Passo a passo

**1. Instalar dependências manualmente:**
```bash
pip install -r requirements.txt
```

**2. Ou usar o instalador automático:**
```bash
01_instalar.bat
```

O script automático:
- Cria o ambiente virtual
- Instala todas as dependências
- Configura e inicializa o banco de dados
- Prepara o ambiente para execução

---

## Configuração

Crie o arquivo `.env` na raiz do projeto com as seguintes variáveis:

```env
SECRET_KEY=troque_essa_chave

# Banco de dados
DATABASE_URL=sqlite:///database.db

# Configurações SMTP
SMTP_SERVER=smtp.exemplo.com
SMTP_PORT=587
SMTP_USER=email@empresa.com
SMTP_PASSWORD=senha
EMAIL_FROM=email@empresa.com

# Autenticação
TOKEN_EXPIRATION=3600
```

> ⚠️ **Nunca versione o arquivo `.env`.** Adicione-o ao `.gitignore`.

---

## Execução

**Método automático (recomendado):**
```bash
02_rodar.bat
```

**Método manual:**
```bash
python run.py
```

---

## Perfis de Usuário

### Administrador
- Gerenciar usuários e permissões
- Editar e excluir produtos
- Visualizar auditoria completa
- Configurar sistema e notificações

### Usuário Padrão
- Visualizar estoque
- Registrar movimentações
- Consultar relatórios básicos

### Resetar administrador

Caso as credenciais administrativas sejam perdidas:
```bash
04_RESETAR_ADMIN.bat
```

---

## Scripts BAT

| Script | Função |
|--------|--------|
| `00_RECRIAR_BANCO_LIMPO.bat` | Recria o banco do zero (apaga dados existentes) |
| `01_instalar.bat` | Instalação completa do sistema |
| `02_rodar.bat` | Inicia o servidor |
| `03_testar_email.bat` | Testa a conexão SMTP |
| `04_RESETAR_ADMIN.bat` | Redefine login e senha do administrador |

---

## API

A arquitetura segue um padrão modular com separação clara de responsabilidades:

```
Frontend → Rotas/API → Regras de Negócio → Banco de Dados
```

| Módulo | Arquivo | Responsabilidade |
|--------|---------|-----------------|
| Auth | `app/api/auth.py` | Login, tokens, sessões |
| Inventory | `app/api/inventory.py` | Produtos, estoque, validade, movimentações |
| Dashboard | `app/api/dashboard.py` | Indicadores e painel principal |
| Reports | `app/api/reports.py` | Relatórios, consultas e exportações |
| Notify | `app/api/notify.py` | Alertas, notificações e e-mails |
| Users | `app/api/users.py` | Usuários, permissões e controle de acesso |
| Audit | `app/api/audit.py` | Auditoria, logs e rastreamento |

---

## Banco de Dados

O sistema suporta **SQLite**, **MySQL** e **PostgreSQL**. Configure via `DATABASE_URL` no `.env`.

**Inicializar banco:**
```bash
python scripts/init_db.py
```

**Recriar banco do zero** (apaga todos os dados):
```bash
00_RECRIAR_BANCO_LIMPO.bat
```

---

## Segurança

- Autenticação via JWT/Token com expiração configurável
- Controle de sessão e permissões por perfil
- Auditoria completa de ações críticas
- Variáveis sensíveis isoladas em `.env`
- Proteção administrativa com reset seguro

---

## Deploy em Produção

Para ambientes de produção, recomenda-se:

- Servidor web: **nginx** ou **Apache** como proxy reverso
- Protocolo: **HTTPS** obrigatório
- Banco de dados: **MySQL** ou **PostgreSQL** (evitar SQLite em produção)
- Backup automático do banco, `.env` e pasta `logs/`
- Monitoramento de logs e firewall configurado

---

## Troubleshooting

**Sistema não inicia**
- Verifique se o Python 3.11+ está instalado e no PATH
- Confirme que todas as dependências foram instaladas (`pip install -r requirements.txt`)
- Verifique se o arquivo `.env` existe e está corretamente preenchido
- Verifique se o banco de dados foi inicializado

**E-mail não é enviado**
- Confirme as configurações de SMTP no `.env`
- Verifique se a porta (587 ou 465) não está bloqueada pelo firewall
- Teste a conexão com `03_testar_email.bat`
- Confirme que a autenticação do servidor SMTP está correta

**Login administrativo não funciona**
```bash
04_RESETAR_ADMIN.bat
```

---

## Changelog

### v11.2 (atual)
- Correções de estabilidade geral
- Ajustes no sistema de tokens
- Melhorias em notificações e alertas
- Refinamentos administrativos

### v11.0
- Sistema de notificações automáticas
- Alertas de validade preventivos
- Melhorias gerais de UX

### v10.0
- Correção de permissões
- Melhorias no módulo administrativo
- Ajustes de autenticação

### v9.0
- Integração SMTP e sistema de e-mail
- Melhorias de segurança

---

## Roadmap

Melhorias planejadas para versões futuras:

- [ ] Dashboard avançado com gráficos analíticos
- [ ] Exportação para PDF e Excel
- [ ] Autenticação em dois fatores (2FA)
- [ ] Integração LDAP / Active Directory
- [ ] Suporte multiempresa
- [ ] API externa documentada
- [ ] Aplicativo mobile

---

## Licença

Projeto privado. Uso interno e corporativo.

---

*EcoStock v11.2 — Token + Alertas + Validade + Notificações*
