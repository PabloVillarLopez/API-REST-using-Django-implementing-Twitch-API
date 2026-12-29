# Twitch API Django REST

API REST desarrollada con Django y Django REST Framework para gestionar usuarios, preferencias de streamers (`like` / `dislike`) y playlists, integrando validación en tiempo real contra la API oficial de Twitch (Helix).

## Características principales

- **CRUD de usuarios (`TwitchUser`)**: gestión básica de perfiles y sus streamers seguidos.
- **Preferencias con upsert (`StreamerPreference`)**: guarda o actualiza la valoración (`like` o `dislike`) de un usuario sobre un streamer tras comprobar que existe en Twitch.
- **Playlists validadas (`UserPlaylist`)**: limpia, normaliza y deduplica listas de streamers separadas por comas, descartando los que no existan en Twitch.
- **Búsqueda de streamers**: consulta directa de datos de un canal en Twitch mediante *query param* o parámetro de ruta.
- **Gestión de tokens OAuth2**: renovación automática del token de aplicación (`client_credentials`) antes de que expire y reintento ante respuestas `401`.
- **Manejo uniforme de errores**: traduce fallos de comunicación con Twitch a `502 Bad Gateway` y conflictos de integridad en base de datos a `409 Conflict`.

## Variables de entorno

Crea un archivo `.env` en la raíz del proyecto con las siguientes claves:

```env
DJANGO_SECRET_KEY=tu_clave_secreta
DB_NAME=twitch_api_django
DB_USER=tu_usuario_mysql
DB_PASSWORD=tu_password_mysql
DB_HOST=127.0.0.1
DB_PORT=3306
TWITCH_CLIENT_ID=tu_client_id_de_twitch
TWITCH_CLIENT_SECRET=tu_client_secret_de_twitch