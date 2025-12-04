import os
import requests
from flask import Flask, request
from dotenv import load_dotenv
from openai import OpenAI

# Cargar variables del archivo .env
load_dotenv()

WHATSAPP_TOKEN = os.getenv("WHATSAPP_TOKEN")
PHONE_NUMBER_ID = os.getenv("WHATSAPP_PHONE_ID")
VERIFY_TOKEN = os.getenv("WHATSAPP_VERIFY_TOKEN")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

print("VERIFY_TOKEN cargado:", repr(VERIFY_TOKEN))
print("PHONE_NUMBER_ID:", repr(PHONE_NUMBER_ID))
print("OPENAI_API_KEY presente:", bool(OPENAI_API_KEY))

if not OPENAI_API_KEY:
    print("⚠️ No se encontró OPENAI_API_KEY en el .env. La IA NO funcionará.")

client = OpenAI(api_key=OPENAI_API_KEY) if OPENAI_API_KEY else None

app = Flask(__name__)

@app.route("/", methods=["GET"])
def home():
    return "Bot de WhatsApp funcionando", 200


def normalize_phone_number(num: str) -> str:
    """
    Normaliza el número al formato E.164 que espera la API.
    Caso especial México: muchas veces llega como 521 + 10 dígitos,
    pero en la lista de destinatarios está como 52 + 10 dígitos.
    """
    if num.startswith("521") and len(num) == 13:
        fixed = "52" + num[3:]
        print(f"Normalizando número MX: {num} -> {fixed}")
        return fixed
    return num


def send_whatsapp_message(to, text):
    """
    Envía un mensaje de texto por WhatsApp usando la Cloud API.
    """
    url = f"https://graph.facebook.com/v21.0/{PHONE_NUMBER_ID}/messages"
    headers = {
        "Authorization": f"Bearer {WHATSAPP_TOKEN}",
        "Content-Type": "application/json"
    }
    payload = {
        "messaging_product": "whatsapp",
        "to": to,
        "type": "text",
        "text": {"body": text}
    }

    print("Enviando mensaje a:", to)
    resp = requests.post(url, headers=headers, json=payload)
    print("Respuesta de WhatsApp API:", resp.status_code, resp.text)


def generar_respuesta_ia(mensaje_usuario: str) -> str:
    """
    Usa OpenAI para generar la respuesta del bot.
    """
    if client is None:
        print("⚠️ No hay cliente de OpenAI configurado.")
        return "Recibí tu mensaje pero aún no tengo configurada la IA correctamente."

    try:
        print("Llamando a OpenAI con:", mensaje_usuario)
        respuesta = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Eres un asistente de WhatsApp amable, en español de México. "
                        "Respondes con mensajes cortos y claros. "
                        "Si te preguntan de autos o mecánica, explicas sencillo."
                    ),
                },
                {"role": "user", "content": mensaje_usuario},
            ],
        )
        texto = respuesta.choices[0].message.content
        print("Respuesta de OpenAI:", texto)
        return texto.strip()
    except Exception as e:
        print("❌ Error llamando a OpenAI:", repr(e))
        return "Recibí tu mensaje pero tuve un problema al generar la respuesta con IA. Intenta de nuevo más tarde."


@app.route("/webhook", methods=["GET", "POST"])
def webhook():
    if request.method == "GET":
        # Parámetros que manda Meta para verificar
        mode = request.args.get("hub.mode")
        token = request.args.get("hub.verify_token")
        challenge = request.args.get("hub.challenge")

        print("GET /webhook =>")
        print("  mode:", repr(mode))
        print("  token recibido:", repr(token))
        print("  VERIFY_TOKEN servidor:", repr(VERIFY_TOKEN))
        print("  challenge:", repr(challenge))

        # Verificación correcta
        if mode == "subscribe" and token == VERIFY_TOKEN and challenge is not None:
            print("✅ Token correcto, devolviendo challenge")
            return challenge, 200
        else:
            print("❌ Token o modo incorrecto, devolviendo 403")
            return "Token de verificación inválido", 403

    if request.method == "POST":
        data = request.get_json()
        print("📩 Evento recibido:", data)

        try:
            # Navegar el JSON que manda WhatsApp
            entry = data.get("entry", [])[0]
            change = entry.get("changes", [])[0]
            value = change.get("value", {})
            messages = value.get("messages", [])

            if messages:
                msg = messages[0]
                from_number_raw = msg["from"]               # número del usuario (521...)
                from_number = normalize_phone_number(from_number_raw)
                text = msg.get("text", {}).get("body", "")

                print(f"Número original: {from_number_raw}, normalizado: {from_number}")
                print(f"Mensaje de {from_number}: {text}")

                # 🔥 USAMOS IA
                respuesta = generar_respuesta_ia(text)
                send_whatsapp_message(from_number, respuesta)

        except Exception as e:
            print("❌ Error procesando el webhook:", e)

        return "EVENT_RECEIVED", 200


if __name__ == "__main__":
    app.run(port=5000, debug=True)

