<div align="center">

# video downloader

guardo clips de x y tiktok sin marca de agua.<br>
una página y un bot de telegram, el mismo código con dos caras.

![python](https://img.shields.io/badge/python-3.10+-1f1f1f?style=flat-square&labelColor=0d1117&logo=python&logoColor=white)
![yt-dlp](https://img.shields.io/badge/yt--dlp-1f1f1f?style=flat-square&labelColor=0d1117)
![telegram](https://img.shields.io/badge/telegram_bot-1f1f1f?style=flat-square&labelColor=0d1117&logo=telegram&logoColor=white)
![render](https://img.shields.io/badge/render-free-1f1f1f?style=flat-square&labelColor=0d1117)

<br>

![inicio de la página](docs/inicio.gif)

<br>

</div>

## qué es

es una herramienta personal para guardar videos de twitter(x) y tiktok sin la marca de agua. me gusta descargar videos de twitter ya sea por que me gusta como se ve artisticamente o porque me da gracia y lo quiera usar como reacción, por lo que usaba mucho paginas de terceros llenas de anuncios. asi que decidi crear la mia propia para evitar esto, y quise que se sintiera como algo mío y no como una página cualquiera.

pegas un enlace, ves el video en la pantalla de un securitron de fallout, y lo descargas. no hay login, no hay base de datos, no guarda nada. el bot de telegram hace lo mismo desde el chat (por ahora solo con twitter).

## demo

https://github.com/user-attachments/assets/c8937ccd-8007-498e-82fa-704b26106237

## cómo funciona

`bot.py` arranca el bot de telegram con polling y, en un hilo aparte, el servidor web de `web.py`. la extracción la hace [yt-dlp](https://github.com/yt-dlp/yt-dlp).

- **bot:** le mandas un enlace de twitter, descarga el video a `downloads/`, te lo envía como .mp4 y lo borra.
- **página:** no guarda nada en disco. saca la dirección directa del video y la retransmite desde el servidor, porque x rechaza (error 403) las peticiones directas del navegador a `video.twimg.com`.
- solo acepta enlaces de `x.com`, `twitter.com` y `tiktok.com` (con los cortos `vm.` y `vt.` incluidos).

## el diseño

la parte funcional es mínima a propósito: pegar, ver, guardar. quería que todo lo demás transmitiera esa sensación a internet antiguo que tanto anhelo.

**hero.** cambia cada vez que entras y sale de una carpeta de imágenes con fotos guardadas y escogidas por mi. encima va la fecha y la hora, en blanco. si la foto es muy clara y no se lee, el reloj se pone rojo.

**el robot.** el reproductor es el securitron de fallout: new vegas, el de la pantalla con una sonrisa. mientras no hay nada, su cara está animada; al pedir un video se llena de estática hasta que carga, y entonces el video ocupa su pantalla. debajo tiene sus controles y tocar la pantalla abre el video más grande.

**los lados.** suben y bajan fragmentos de letras de canciones, como un registro corriendo mientras la página está abierta. cada visita muestra dos fragmentos distintos, uno a cada lado. en el celular quedan de fondo, casi invisibles.


## estructura

```
bot.py             bot de telegram y arranque del servidor web
web.py             servidor: sirve la página y retransmite el video
frases.txt         los textos que suben y bajan a los lados
static/
  index.html       la página
  style.css
  app.js
  hero/            fotos de la cabecera (una al azar por visita)
  securitron/      el cuerpo del robot y su cara animada
  fonts/           liberation sans narrow (con su licencia)
requirements.txt   dependencias con versión fija
```

## correrlo en local

necesitas python 3.10 o superior y un token de bot (se pide a [@BotFather](https://t.me/BotFather)). ffmpeg es opcional: yt-dlp lo usa para unir video y audio cuando x los entrega por separado.

```bash
git clone https://github.com/raeniclus/twitter-video-downloader-bot.git
cd twitter-video-downloader-bot

python -m venv venv
venv\Scripts\Activate.ps1        # windows (powershell)
source venv/bin/activate         # linux / macos

pip install -r requirements.txt

$env:TELEGRAM_BOT_TOKEN="tu_token"     # windows (powershell)
export TELEGRAM_BOT_TOKEN="tu_token"   # linux / macos

python bot.py
```

la página queda en `http://localhost:10000`. el puerto se cambia con la variable `PORT`.

## en render

está pensado para el plan gratis, como **web service** (no como background worker: el plan gratis exige que algo escuche en un puerto http, y `web.py` cumple eso).

1. nuevo web service y conectas el repo.
2. build command: `pip install -r requirements.txt`
3. start command: `python bot.py`
4. instance type: free
5. variable de entorno `TELEGRAM_BOT_TOKEN` con el token.

cada `git push` a `main` vuelve a desplegar solo.

**para que no se duerma:** el plan gratis suspende el servicio tras 15 minutos sin visitas, y con eso el bot deja de responder. yo uso [UptimeRobot](https://uptimerobot.com) (http, cada 5 minutos, apuntando a la dirección raíz). la raíz responde al instante sin consultar a twitter.

## ponerle tus cosas

- **fotos del hero:** copia la imagen a `static/hero/`, haz push y listo. no hay que registrarla en ningún lado. peso optimo: entre 100 y 300 kb.
- **textos de los lados:** edita `frases.txt`. dos líneas en blanco separan un fragmento del siguiente; una sola línea en blanco dentro de un fragmento queda como pausa.
- **el reloj rojo:** el umbral de claridad está en `checkLight()` dentro de `static/app.js`.

## limitaciones

- telegram solo deja enviar archivos de hasta 50 mb. los más pesados fallan en el bot, pero se ven y se bajan desde la página.
- render puede reiniciar el servicio gratis cuando quiera. después de un reinicio la primera petición tarda más.
- el video de la página pasa por el servidor, así que cuenta contra el ancho de banda del plan.
- no tiene autenticación: cualquiera que conozca la dirección o el nombre del bot lo puede usar.
- solo funciona con lo que yt-dlp pueda extraer. publicaciones privadas o restringidas, y tiktoks que son fotos, no.
- tiktok a veces bloquea las ips de servidores como las de render, así que algunos enlaces fallan de forma intermitente.
- youtube no, bloquea las ips de la nube.

## mantenimiento

x y tiktok cambian seguido y las versiones viejas de yt-dlp dejan de funcionar. si las descargas empiezan a fallar, sube la versión de yt-dlp en `requirements.txt` y haz push. las más nuevas piden python 3.11 o superior, así que revisa la versión de python del servicio antes.

tiktok necesita que yt-dlp imite a un navegador real, por eso se instala `yt-dlp[curl-cffi]` y no solo `yt-dlp`. si una descarga falla, la causa exacta queda en los logs de render.

## créditos

idea, diseño y personalidad: [raeniclus](https://github.com/raeniclus). código armado con ayuda de la ia.

descarga solo lo que tengas derecho a guardar y respeta los términos de uso de x.

licencia mit.