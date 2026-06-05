# Portal de Privacidade e LGPD - Protótipo

Este projeto é um protótipo de um fluxo de solicitação de direitos de titular (LGPD), configurado inicialmente para a Sociedade Esportiva Palmeiras. Ele contém uma interface de usuário em HTML e um servidor backend em Python responsável por enviar e-mails de confirmação.

## Estrutura do Projeto

- `palmeiras_lgpd_flow (1).html`: Interface web principal que contém o formulário para o usuário realizar suas solicitações de privacidade (LGPD).
- `feedback_confirmation_server.py`: Servidor HTTP em Python que disponibiliza a rota `/send-confirmation` para enviar os e-mails de confirmação usando SMTP.
- `.env.example` / `.env`: Arquivos para configuração das variáveis de ambiente, como as credenciais de envio de e-mail.

## Como Executar

### 1. Configurar o Ambiente
Copie o arquivo `.env.example` para um novo arquivo chamado `.env` e preencha com os seus dados de SMTP:
```ini
FEEDBACK_SERVER_HOST=127.0.0.1
FEEDBACK_SERVER_PORT=8000

SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=seuemail@gmail.com
SMTP_PASSWORD=sua-senha-de-app
SMTP_FROM=seuemail@gmail.com
SMTP_USE_TLS=true
```

### 2. Rodar o Servidor Backend
Inicie o servidor de confirmação (requer Python instalado):
```bash
python feedback_confirmation_server.py
```
O servidor ficará rodando em `http://127.0.0.1:8000`.

### 3. Abrir o Frontend
Basta abrir o arquivo `palmeiras_lgpd_flow (1).html` no seu navegador de preferência e testar o fluxo. Ao finalizar uma solicitação, a página se comunicará com o servidor backend para enviar o e-mail de confirmação.

## Funcionalidades
- Recebe as solicitações de dados/LGPD via formulário.
- Envia um e-mail de confirmação em texto e HTML para o titular que fez a solicitação.
- Possui um modo de "fallback" local caso o SMTP não esteja configurado corretamente (os e-mails são apenas impressos no terminal do servidor).
