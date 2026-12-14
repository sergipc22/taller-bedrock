# Taller: tu asistente con Amazon Bedrock

Un chat que responde con la información de **tus documentos**, usando Amazon Bedrock.
Todo funciona en tu Codespace: no instalas nada.

[Abrir en Codespaces](https://codespaces.new/sergipc22/taller-bedrock)

## Tres pasos

1. **Pega tus claves.** Ejecuta `./arrancar` una vez: te crea el fichero `.env`. Ábrelo, pega las claves de AWS que te ha dado el profesor después de cada `=` y guarda.
2. **Arranca.** En la terminal, ejecuta:
   ```
   ./arrancar
   ```
   Se abrirá el asistente en el navegador (pestaña "Asistente" en el panel de puertos).
3. **Personalízalo.** Edita `config.yaml` (nombre, color, bienvenida, `knowledge_base_id`, prompt...), guarda y recarga la página del asistente.

## Problemas frecuentes

- **No se abre el navegador o dice que el puerto está ocupado.** Mira la pestaña "Puertos" y abre el 8080. Si hay otro `./arrancar` en marcha, ciérralo con `Ctrl+C`.
- **`./arrancar` me dice que falta una clave.** Abre `.env`: la variable que nombra el mensaje está vacía o todavía dice `PEGA_AQUI...`. No pongas comillas ni espacios.
- **El asistente muestra un error de configuración.** Lee el mensaje: dice qué valor de `config.yaml` falla. Revisa sobre todo el `knowledge_base_id` (10 caracteres) y la sangría del fichero.
- **Error de acceso a AWS.** Las claves están mal copiadas o han caducado. Vuelve a copiarlas en `.env` y ejecuta `./arrancar` otra vez (las claves se leen solo al arrancar). Si sigue igual, pídele otras al profesor.

## Cómo funciona por dentro

```
 Navegador (React)  ──►  Backend FastAPI (en tu Codespace)  ──►  Amazon Bedrock
   el chat que ves        guarda las claves de AWS               Knowledge Base (busca en tus documentos)
                          arma el prompt y las citas             + modelo (redacta la respuesta)
```

Las claves de AWS están solo en el backend (se leen de `.env`). El navegador nunca las ve: si estuvieran en el código del navegador, cualquiera podría abrirlo y copiarlas. Por eso el navegador habla solo con tu backend, y es el backend quien llama a Bedrock.

Mapa de `app/`:

| Fichero | Qué hace |
|---|---|
| `backend/taller/config.py` | Lee y valida `config.yaml` |
| `backend/taller/prompt.py` | Construye el prompt con los fragmentos de tus documentos |
| `backend/taller/citations.py` | Convierte las referencias del modelo en citas con su fuente |
| `backend/taller/errors.py` | Traduce errores de AWS a mensajes claros |
| `backend/taller/models.py` | Construye el ARN del modelo que pide Bedrock (los perfiles de inferencia `eu.…` llevan la cuenta; los modelos base, no) |
| `backend/taller/bedrock.py` | Las llamadas a Amazon Bedrock |
| `backend/taller/main.py` | La aplicación FastAPI: `/api` y la web compilada |
| `frontend/src/chat/` | La interfaz del chat (React) |
