from dotenv import load_dotenv
import os
import requests

# Cargar variables del archivo .env
load_dotenv()

WHATSAPP_TOKEN = os.getenv("WHATSAPP_TOKEN")
PHONE_NUMBER_ID = os.getenv("PHONE_NUMBER_ID")
RECIPIENT_PHONE = os.getenv("RECIPIENT_PHONE")

API_VERSION = "v22.0"
WHATSAPP_URL = f"https://graph.facebook.com/{API_VERSION}/{PHONE_NUMBER_ID}/messages"

def send_whatsapp_text(to: str, message: str):
    """
    Envía un mensaje de texto de WhatsApp usando la Cloud API.
    """
    headers = {
        "Authorization": f"Bearer {WHATSAPP_TOKEN}",
        "Content-Type": "application/json"
    }

    data = {
        "messaging_product": "whatsapp",
        "to": to,
        "type": "text",
        "text": {
            "preview_url": False,
            "body": message
        }
    }

    response = requests.post(WHATSAPP_URL, headers=headers, json=data)

    print("Código de respuesta:", response.status_code)
    try:
        print("Respuesta de la API:", response.json())
    except Exception:
        print("Texto bruto:", response.text)

if __name__ == "__main__":
    mensaje = "Hola 👋, este mensaje lo envió mi bot en Python."
    print("Enviando mensaje a:", RECIPIENT_PHONE)
    send_whatsapp_text(RECIPIENT_PHONE, mensaje)
    print("Listo, revisa tu WhatsApp.")
