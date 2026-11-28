# Exportar datos de un workspace de Postman

## 1. Generar la API key

Iniciá sesión en Postman y, manteniendo la sesión abierta, abrí la página exacta de claves: <https://apirest-service.postman.co/settings/me/api-keys>. Si Postman te redirige, vuelve a iniciar sesión y vuelve a abrir ese enlace. En la sección de API keys, elegí **Generate API Key**, asignale un nombre y generala. Copiala para ingresarla cuando el script la solicite.

La API key es una credencial privada: Postman la usa en el header `X-API-Key` y permite acceder a los recursos de Postman a los que tu cuenta tenga permiso. No la pongas en el código, en un argumento de terminal, en un archivo del repo ni en una captura. Generación y autenticación están descritas en la [documentación oficial de API keys](https://learning.postman.com/docs/reference/postman-api/authentication).

## 2. Obtener el ID del workspace

En Postman, abrí el workspace que querés exportar. En **Overview**, abrí el menú de tres puntos de la esquina superior derecha y elegí copiar el ID del workspace. Esa es la cadena que necesita el script; no pegues la URL completa.

En URLs web puede aparecer como el segmento después de `~` en una dirección similar a `https://apirest-service.postman.co/workspace/Nombre~<workspace-id>/overview`. Si está disponible, preferí **Copy workspace ID** para evitar confundir el ID con el nombre. Postman describe ese método en [cómo encontrar el ID de un elemento](https://learning.postman.com/help/faqs/collections-and-workspaces/how-to-find-the-id-of-an-element-in-postman).

## 3. Preparar Python y la dependencia

Se necesita Python 3 y el paquete `requests`. Para mantener la dependencia fuera del checkout de Ronda, creá un entorno virtual bajo tu carpeta personal.

En macOS o Linux, desde una terminal:

```sh
cd /ruta/a/ronda
python3 -m venv "$HOME/.venvs/ronda-postman-export"
source "$HOME/.venvs/ronda-postman-export/bin/activate"
python -m pip install requests
```

En Windows PowerShell:

```powershell
Set-Location C:\ruta\a\ronda
py -m venv "$HOME\.venvs\ronda-postman-export"
& "$HOME\.venvs\ronda-postman-export\Scripts\Activate.ps1"
python -m pip install requests
```

## 4. Ejecutar sin exponer la clave

Desde la carpeta del proyecto y con el entorno virtual activo, ejecutá:

```sh
python exampleExportPostmanWorkspace.py
```

El programa solicita primero la API key mediante una entrada oculta (`getpass`): los caracteres no se muestran mientras escribís. Luego solicita el ID del workspace, que no es secreto. La clave solo se usa en memoria para enviar `X-Api-Key`; el script no la escribe en archivos ni la imprime. Ejecutalo en una terminal interactiva normal, no redirijas la entrada ni uses un entorno que muestre lo que se escribe en `getpass`.

Por defecto, los archivos van a `~/PostmanExport`, fuera del checkout. Si querés elegir otra carpeta, configurá `POSTMAN_EXPORT_DIR` antes de ejecutar el script. Por ejemplo, en macOS o Linux:

```sh
POSTMAN_EXPORT_DIR="$HOME/Documents/Postman export" python exampleExportPostmanWorkspace.py
```

En PowerShell:

```powershell
$env:POSTMAN_EXPORT_DIR = "$HOME\Documents\Postman export"
python exampleExportPostmanWorkspace.py
```

La variable solo contiene una ruta; no pongas la API key allí.

## 5. Archivos generados

El script exporta estos datos del workspace:

- `collections/<nombre>.json`: detalle JSON de cada colección.
- `environments/<nombre>.json`: detalle JSON de cada entorno.
- `globals.json`: variables globales del workspace.

Los tres destinos se encuentran dentro de `POSTMAN_EXPORT_DIR` (o de `~/PostmanExport` si no configuraste esa variable). El script no borra la carpeta antes de exportar; puede dejar archivos antiguos de ejecuciones anteriores. Si necesitás una copia limpia, elegí una carpeta de salida nueva y vacía. Protegé esa carpeta: los JSON de entornos y globals pueden contener valores sensibles. Revisalos y guardalos de forma segura; no los agregues al repositorio.

La lista de colecciones usa páginas de hasta 100 registros y espera 1,1 segundos entre páginas; las colecciones y entornos se descargan individualmente con pausas de 0,3 segundos. Globals se obtiene con el endpoint de variables globales del workspace. Los endpoints y parámetros se pueden consultar en la [API de colecciones](https://learning.postman.com/api-docs/api-reference/collections/get-collections), la [API de entornos](https://learning.postman.com/api-docs/api-reference/environments/get-environments/) y [Get global variables](https://learning.postman.com/api-docs/api-reference/workspaces/get-workspace-global-variables).

## Errores y límites

- Una API key inválida o sin permiso normalmente produce HTTP `401` o `403`. El listado inicial de colecciones y el de entornos detienen el script si la petición falla; `requests` muestra el error HTTP o de conexión. Las peticiones tienen un timeout de 30 segundos.
- Un ID incorrecto puede devolver HTTP `200` y una lista vacía para el endpoint de colecciones. Comprobá el ID copiado en Postman si aparece `Found 0 collections` inesperadamente.
- Si falla la descarga individual de una colección o entorno, el script muestra su código HTTP, continúa con los siguientes elementos y lo incluye como fallo en el resumen. Si globals falla, lo informa en el resumen, pero la ejecución no termina con un código de salida distinto de cero.
- La API puede responder `429` al alcanzar límites de uso. El script pausa 0,3 segundos entre las descargas individuales; un error en un listado inicial detiene la ejecución y un error en una descarga individual queda contado como fallo. Revisá el límite o el permiso del plan/cuenta si el problema persiste. Postman advierte que disponibilidad y límites pueden depender de región, plan y endpoint en su [referencia de API](https://learning.postman.com/api-docs/api-reference).
- El exportador cubre colecciones, entornos y globals de un workspace. No descarga otros elementos como APIs/especificaciones, mocks, monitors, documentos, flows o metadatos e historial del workspace. Por eso no sustituye una exportación completa de todos los datos de la cuenta de Postman.
- Los nombres se convierten a nombres de archivo seguros; nombres distintos que se conviertan al mismo texto pueden terminar escribiendo el mismo archivo. Revisá el directorio si hay nombres de colección o entorno muy similares.
