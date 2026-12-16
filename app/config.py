import os
from datetime import timedelta

basedir = os.path.abspath(os.path.dirname(os.path.dirname(__file__)))

DEV_SECRET_KEY = "dev-key-troque-em-producao"


class Config:
    # APP_ENV=production é definido no Dockerfile/fly.toml; local fica desligado
    PRODUCTION = os.environ.get("APP_ENV") == "production"

    # assina o cookie de login do painel; em produção a aplicação não sobe sem uma chave própria
    SECRET_KEY = os.environ.get("SECRET_KEY", DEV_SECRET_KEY)
    SESSION_COOKIE_SECURE = PRODUCTION
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    PERMANENT_SESSION_LIFETIME = timedelta(hours=12)
    # o formulário do painel vale enquanto o login valer (antes vencia em 1 hora com a tela aberta)
    WTF_CSRF_TIME_LIMIT = None

    _db_url = os.environ.get("DATABASE_URL", f"sqlite:///{os.path.join(basedir, 'dunnitec.db')}")
    # Fly.io/Heroku às vezes fornecem "postgres://", o SQLAlchemy exige "postgresql://"
    if _db_url.startswith("postgres://"):
        _db_url = _db_url.replace("postgres://", "postgresql://", 1)
    SQLALCHEMY_DATABASE_URI = _db_url
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # fotos dos sabores enviadas pelo painel (em produção: volume do Fly, ver fly.toml)
    UPLOAD_FOLDER = os.environ.get("UPLOAD_FOLDER", os.path.join(basedir, "instance", "uploads"))
    MAX_CONTENT_LENGTH = 15 * 1024 * 1024  # foto de celular de até 15 MB

    DEFAULT_TENANT_SLUG = os.environ.get("DEFAULT_TENANT_SLUG", "dunnitec")
    # vídeo "como pedir" no site (arquivo em UPLOAD_FOLDER); vazio = sem o botão.
    HOWTO_VIDEO = os.environ.get("HOWTO_VIDEO", "")
    # avisos no celular (Web Push): chaves VAPID; sem elas os avisos ficam desligados (services/push.py)
    VAPID_PUBLIC_KEY = os.environ.get("VAPID_PUBLIC_KEY", "")
    VAPID_PRIVATE_KEY = os.environ.get("VAPID_PRIVATE_KEY", "")
    VAPID_SUBJECT = os.environ.get("VAPID_SUBJECT", "https://fomio.com.br")

    # Pix automático pelo Mercado Pago (services/mercadopago.py): credencial de produção da conta do dono.
    # Vazio = Pix pela chave da loja, conferido à mão. Fica nos secrets do Fly, nunca no código.
    MP_ACCESS_TOKEN = os.environ.get("MP_ACCESS_TOKEN", "")
    MP_PAYER_DOMAIN = os.environ.get("MP_PAYER_DOMAIN", "fomio.com.br")

    # Atendente virtual do site (services/assistant.py): chave da API da Anthropic, nos secrets do Fly.
    # Vazio = o chat não aparece. AI_DAILY_LIMIT = teto de respostas por dia (controle de gasto).
    ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")
    AI_MODEL = os.environ.get("AI_MODEL", "claude-opus-5-5")
    AI_DAILY_LIMIT = int(os.environ.get("AI_DAILY_LIMIT", "300"))
    # Atendimento pelo WhatsApp (API oficial da Meta; services/wa_cloud.py e services/wa_flow.py). Sem o token, o
    # robô e a conversa de teste do painel funcionam, mas nada é enviado ao WhatsApp.
    WA_ACCESS_TOKEN = os.environ.get("WA_ACCESS_TOKEN", "")
    WA_VERIFY_TOKEN = os.environ.get("WA_VERIFY_TOKEN", "")
    WA_APP_SECRET = os.environ.get("WA_APP_SECRET", "")
    WA_GRAPH_VERSION = os.environ.get("WA_GRAPH_VERSION", "v23.0")
    WA_AI_DAILY_LIMIT = int(os.environ.get("WA_AI_DAILY_LIMIT", "1500"))  # respostas da IA por loja por dia
    WA_SYNC = os.environ.get("WA_SYNC") == "1"  # trata a mensagem dentro do aviso da Meta (só para depurar)

    # Nome usado nas mensagens de pedido enviadas via WhatsApp
    SITE_NAME = "Delivery"
