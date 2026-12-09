# Misterio nuestro mundo 🌍 — Automatización de YouTube

Este repositorio contiene una base para producir videos originales en español y subirlos a YouTube mediante GitHub Actions.

## Programación
- Lunes 15:00 hora de Nicaragua: video largo
- Miércoles 15:00: Short
- Viernes 15:00: video largo

## Configuración necesaria
En Settings → Secrets and variables → Actions agrega:
- OPENAI_API_KEY
- ELEVENLABS_API_KEY
- ELEVENLABS_VOICE_ID
- PEXELS_API_KEY
- YOUTUBE_CLIENT_ID
- YOUTUBE_CLIENT_SECRET
- YOUTUBE_REFRESH_TOKEN

Debes configurar Google Cloud, activar YouTube Data API v3 y autorizar OAuth con el permiso youtube.upload. Nunca publiques claves ni tokens en archivos.

## Importante
El flujo inicial sube los videos como **privados** para que puedas comprobar narración, imágenes, derechos y exactitud antes de hacerlos públicos. No garantiza monetización. YouTube puede rechazar contenido repetitivo, producido en masa o reutilizado sin valor añadido. Usa investigación, guiones y edición originales; verifica licencias de cada recurso.

## Archivos
- .github/workflows/create-video.yml: calendario y ejecución.
- create_video.py: guion, voz, clips, montaje y subida.
- requirements.txt: dependencias.

GitHub Actions puede ejecutar el proceso en la nube, pero los servicios de IA, voz y clips pueden tener límites o costes propios.
