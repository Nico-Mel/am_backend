import json
import requests
import base64
from app.core.config import get_settings

settings = get_settings()

def analizar_danio_vehiculo(image_url: str) -> dict:
    """
    Solución REST Directa: Ahora descarga la foto si es una URL, o lee texto.
    """
    api_key = settings.GEMINI_API_KEY
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={api_key}"

    prompt = """
    Eres un jefe de taller mecánico experto. Revisa esta imagen de un vehículo dañado (o su descripción).
    Estas son nuestras únicas categorías de servicio disponibles:
    - "Falla de Motor"
    - "Cambio de Aceite"
    - "Cortocircuito"
    - "Batería Descargada"
    - "Llanta Pinchada"
    - "Aro Doblado"

    Analiza el problema y decide cuál de estas categorías exactas aplica mejor.
    
    RESPONDE ESTRICTAMENTE EN ESTE FORMATO JSON, SIN TEXTO ADICIONAL:
    {
        "categoria_recomendada": "Nombre exacto de la categoría",
        "ia_confianza": 95,
        "descripcion_ia": "Breve descripción de lo que ves"
    }
    """
    
    try:
        # Si mandan un link de AWS (o cualquier link http), descargamos la foto para la IA
        if image_url and image_url.startswith("http"):
            respuesta_imagen = requests.get(image_url)
            respuesta_imagen.raise_for_status()
            imagen_base64 = base64.b64encode(respuesta_imagen.content).decode('utf-8')
            
            payload = {
                "contents": [{
                    "parts": [
                        {"text": prompt},
                        {
                            "inline_data": {
                                "mime_type": "image/jpeg", 
                                "data": imagen_base64
                            }
                        }
                    ]
                }]
            }
        else:
            # Si no es un link, asumimos que es texto puro o la descripción verbal
            texto_final = f"{prompt}\n\nDescripción del problema: {image_url}"
            payload = {
                "contents": [{"parts": [{"text": texto_final}]}]
            }
            
        # Hacemos la petición a Google
        response = requests.post(url, json=payload, headers={'Content-Type': 'application/json'})
        
        if response.status_code != 200:
            print(f"🚨 Queja de Google: {response.text}")
            raise ValueError("Google rechazó la petición")

        data = response.json()
        texto_ia = data['candidates'][0]['content']['parts'][0]['text']
        
        json_response = texto_ia.replace("```json", "").replace("```", "").strip()
        return json.loads(json_response)
        
    except Exception as e:
        print(f"🚨 Fallback activado por error: {e}")
        return {
            "categoria_recomendada": "Falla de Motor",
            "ia_confianza": 50,
            "descripcion_ia": "No se pudo analizar."
        }