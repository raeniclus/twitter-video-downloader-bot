# 🎬 X (Twitter) Video Downloader + WhatsApp Sticker Bot

Un bot de Telegram eficiente, ligero y libre de anuncios para descargar videos de X (Twitter) directamente a tu dispositivo con un solo toque desde el menú de compartir. Incluye una página web mínima para el mismo fin y un bot de WhatsApp de uso personal que convierte imágenes, videos cortos y GIF en stickers.

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Telegram](https://img.shields.io/badge/Telegram_Bot_API-2CA5E0?style=for-the-badge&logo=telegram&logoColor=white)
![WhatsApp](https://img.shields.io/badge/WhatsApp_Cloud_API-25D366?style=for-the-badge&logo=whatsapp&logoColor=white)
![yt-dlp](https://img.shields.io/badge/yt--dlp-red?style=for-the-badge)

---

## 🚀 Motivación del Proyecto

Las herramientas y páginas web de terceros para descargar videos de X suelen estar saturadas de publicidad agresiva, acortadores de enlaces y pop-ups incómodos. Este proyecto nace para **resolver ese problema**, ofreciendo una solución limpia, rápida y automatizada que se integra directamente con el flujo nativo de compartir en smartphones.

Crear stickers de WhatsApp desde el celular también es un proceso engorroso, así que el mismo servidor incluye un bot que lo reduce a enviar un archivo y recibir el sticker.

---

## ✨ Características

- 📩 **Integración Nativa:** Comparte el enlace del tweet directamente desde la app de X hacia Telegram.
- 🚫 **Cero Publicidad:** Sin anuncios, acortadores ni redirecciones.
- ⚡ **Descarga Directa:** Entrega el archivo en formato `.mp4` listo para guardar en la galería del teléfono.
- 🌐 **Página web alternativa:** La raíz del servidor (`/`) permite pegar un enlace de X y ver o guardar el video desde el navegador.
- 🖼️ **Stickers de WhatsApp:** Envía una imagen, un video corto o un GIF y recibe un sticker (WebP 512×512). Conserva la proporción de la imagen y rellena con transparencia. Los animados se comprimen hasta caber en el límite de 500 KB.
- 🔒 **Uso personal:** El bot de WhatsApp solo responde a un número autorizado y valida la firma de cada petición de Meta.
- 🧹 **Gestión Eficiente de Memoria:** Limpieza automática de archivos temporales en el servidor tras cada envío exitoso.
- 📡 **Despliegue 24/7:** Preparado para ejecutarse de forma continua como *Web Service* en plataformas Cloud (por ejemplo Render), con un ping periódico para que no se duerma.

---

## 🛠️ Tecnologías Utilizadas

- **[Python](https://www.python.org/):** Lenguaje principal.
- **[python-telegram-bot](https://python-telegram-bot.org/):** Wrapper asíncrono para interactuar con la API de Telegram.
- **[yt-dlp](https://github.com/yt-dlp/yt-dlp):** Motor de extracción y procesamiento de video.
- **[WhatsApp Cloud API](https://developers.facebook.com/docs/whatsapp/cloud-api):** Recepción y envío de mensajes de WhatsApp.
- **[Pillow](https://python-pillow.org/):** Conversión de imágenes a stickers.
- **[imageio-ffmpeg](https://github.com/imageio/imageio-ffmpeg):** Trae un binario de ffmpeg para convertir videos a stickers animados.

---

## 📂 Estructura del Proyecto

```text
.
├── bot.py               # Bot de Telegram (polling) y arranque del servidor web
├── web.py               # Servidor HTTP: página web, ping y rutas del webhook de WhatsApp
├── whatsapp.py          # Webhook de WhatsApp: verificación, firma, descarga y envío
├── stickers.py          # Conversión de imagen/video a sticker WebP
├── test_stickers.py     # Autocomprobaciones (conversión y webhook)
├── requirements.txt     # Dependencias de Python
├── .gitignore           # Exclusión de credenciales y carpetas temporales
└── README.md            # Documentación del proyecto
```

---

## ⚙️ Instalación y Configuración Local

### Prerrequisitos

* **Python 3.10** o superior.
* Token de Bot obtenido mediante **[@BotFather](https://t.me/BotFather)** en Telegram.
* (Opcional) Una app de WhatsApp en Meta for Developers para los stickers, ver la sección más abajo.

### Pasos de ejecución

1. **Clonar el repositorio:**
```bash
git clone https://github.com/raeniclus/twitter-video-downloader-bot.git
cd twitter-video-downloader-bot
```

2. **Crear y activar un entorno virtual (opcional pero recomendado):**
```bash
python -m venv venv
```

* **En Windows (PowerShell):**
```powershell
.\venv\Scripts\activate
```

* **En Linux/macOS:**
```bash
source venv/bin/activate
```

3. **Instalar dependencias:**
```bash
pip install -r requirements.txt
```

4. **Configurar la Variable de Entorno:**

* **En Windows (PowerShell):**
```powershell
$env:TELEGRAM_BOT_TOKEN="tu_token_aqui"
```

* **En Linux/macOS:**
```bash
export TELEGRAM_BOT_TOKEN="tu_token_aqui"
```

5. **Iniciar el bot:**
```bash
python bot.py
```

6. **Comprobar el código (opcional):**
```bash
python test_stickers.py
```

---

## ☁️ Despliegue en la Nube (Render.com)

1. Crea un nuevo **Web Service** en [Render](https://render.com/). Debe ser Web Service y no Background Worker, porque el servidor HTTP necesita un puerto público.
2. Conecta tu repositorio de GitHub `twitter-video-downloader-bot`.
3. Configura los parámetros de inicio:

* **Build Command:** `pip install -r requirements.txt`
* **Start Command:** `python bot.py`

4. En la sección **Environment Variables**, agrega `TELEGRAM_BOT_TOKEN` (y las de WhatsApp si las usas, ver tabla más abajo).
5. Haz clic en **Create Web Service**.
6. Para que el plan gratuito no se duerma por inactividad, crea un monitor en un servicio como [UptimeRobot](https://uptimerobot.com/) que haga ping a `https://<tu-servicio>.onrender.com/` cada 5 minutos.

---

## 💬 Bot de stickers para WhatsApp

Es opcional: si no defines las variables `WA_*`, las rutas de WhatsApp responden 404 y el resto del servidor funciona igual.

### Variables de entorno

| Variable | Qué es |
| --- | --- |
| `WA_TOKEN` | Token de acceso de la WhatsApp Cloud API. |
| `WA_PHONE_ID` | ID del número de teléfono (no es el número en sí). |
| `WA_VERIFY_TOKEN` | Texto que eliges tú; Meta lo envía al registrar el webhook. |
| `WA_APP_SECRET` | Secreto de la app de Meta, usado para validar la firma de cada petición. |
| `WA_ALLOWED_NUMBER` | Tu número con código de país, solo dígitos (por ejemplo `51999999999`). |
| `WA_GRAPH_VERSION` | Opcional. Versión de la Graph API, por defecto `v23.0`. |

### Configuración en Meta

1. Crea una app en [Meta for Developers](https://developers.facebook.com/) y agrega el producto **WhatsApp**.
2. Copia el ID del número de prueba y agrega tu número como destinatario autorizado.
3. Genera un token de acceso. El temporal caduca en pocas horas, así que para uso continuo crea uno permanente con un usuario del sistema.
4. En la configuración del webhook usa como URL `https://<tu-servicio>.onrender.com/whatsapp` y como token de verificación el valor de `WA_VERIFY_TOKEN`.
5. Suscríbete al campo `messages`.

### Uso

Escribe al número de prueba desde tu WhatsApp y envía una imagen, un video corto o un GIF. El bot responde con el sticker.

**Límites de WhatsApp que respeta el bot:** estáticos de hasta 100 KB y animados de hasta 500 KB, ambos en 512×512. Si un video no cabe después de bajar calidad, fps y duración, el bot avisa del error.

---

## 📜 Licencia

Distribuido bajo la Licencia MIT.
