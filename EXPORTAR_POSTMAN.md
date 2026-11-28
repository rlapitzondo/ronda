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

El script escribe todos los archivos bajo `POSTMAN_EXPORT_DIR` (o `~/PostmanExport` si no configuraste esa variable):

- `ronda-workspace.json`: un único workspace nativo de Ronda con todas las colecciones descargadas correctamente, sus requests, variables de colección, los entornos descargados y las variables globales. Es la salida recomendada para importar todo de una vez.
- `collections/<nombre>.json`: una colección individual en el formato Postman Collection v2.1, compatible con la importación de colecciones de Ronda.
- `environments/<nombre>.json`: detalle JSON de cada entorno de Postman.
- `globals.json`: variables globales del workspace.

El directorio no se borra antes de exportar; puede conservar archivos de ejecuciones anteriores. Si necesitás una copia limpia, elegí una carpeta de salida nueva y vacía. Protegé esa carpeta: los archivos de variables pueden contener datos sensibles. El script no imprime ni guarda la API key que ingresaste, pero los valores exportados de Postman pueden ser sensibles.

La lista de colecciones usa páginas de hasta 100 registros y espera 1,1 segundos entre páginas; colecciones y entornos se descargan individualmente con pausas de 0,3 segundos. Globals se obtiene del endpoint de variables globales. Postman documenta la respuesta de colección como un objeto `collection` que contiene `info` e `item`, los entornos como un objeto `environment` con `values` y las variables globales bajo `values`; el script normaliza esos envoltorios al generar el workspace nativo. Consultá la [API de colecciones](https://learning.postman.com/api-docs/api-reference/collections/get-collection), la [API de entornos](https://learning.postman.com/api-docs/api-reference/environments/get-environment) y [Get global variables](https://learning.postman.com/api-docs/api-reference/workspaces/get-workspace-global-variables).

## Importar todas las colecciones en Ronda

1. Abrí Ronda y elegí **Espacio de trabajo → ⋯ → Importar espacio de trabajo…**.
2. Seleccioná `ronda-workspace.json` dentro de la carpeta de salida.
3. Confirmá el reemplazo del workspace local cuando Ronda lo solicite. La importación carga todas las colecciones y variables del archivo en una sola acción.

Para importar una o varias colecciones individuales, abrí el menú ⋯ de **Colecciones**. Elegí **Agregar colección(es) desde JSON** y seleccioná varios archivos de `collections/`, o elegí **Importar carpeta de colecciones…** y seleccioná directamente esa carpeta. La selección de carpeta incluye sus subcarpetas; Ronda procesa los archivos `.json` y agrega cada colección válida por separado. Acepta tanto el formato v2.1 con `info` e `item` en la raíz como la respuesta de la API de Postman envuelta en `collection`. JSON incompatibles se omiten y muestran un aviso. No se requiere elegir una cantidad fija. Los archivos individuales de `environments/` y `globals.json` se conservan para consulta o respaldo; para importarlos junto con todas las colecciones, usá `ronda-workspace.json`.

Si alguna colección o entorno falló al descargarse, el workspace consolidado incluye solo los elementos obtenidos correctamente y el script lo advierte al terminar. Repetí la exportación después de resolver el error antes de tratarlo como una copia completa.

## Qué se conserva y qué se transforma

El archivo consolidado usa el formato nativo de Ronda para que la importación de múltiples colecciones sea una sola acción. Conserva los nombres de colecciones, requests, URLs, métodos compatibles, query params, headers, cuerpos compatibles, variables habilitadas y tipos de autenticación Bearer, Basic y API Key. Los requests anidados en carpetas Postman se aplanan porque Ronda no tiene carpetas; el nombre de cada request incluye su ruta, por ejemplo `Carpeta / Subcarpeta / Request`.

El modelo de Ronda no representa todos los metadatos de Postman. En particular:

- Los scripts pre-request y post-response se incluyen, pero quedan deshabilitados por seguridad.
- Los archivos binarios y adjuntos conservan el nombre o la ruta de origen, no sus bytes; hay que volver a seleccionar los archivos en Ronda.
- Ronda usa mapas simples de nombre/valor para variables: los valores deshabilitados se omiten y los flags de secreto o metadatos de Postman no se conservan. Si Postman no devuelve el valor de una variable secreta, Ronda la recibe vacía.
- Autenticación OAuth, Digest, AWS y otros tipos no representados por Ronda no se convierten; los tipos admitidos son Bearer, Basic y API Key.
- Un método HTTP que Ronda no admite se convierte a `GET` y su método original queda anotado en el nombre del request.
- Descripciones/metadatos de colecciones y entornos, responses de ejemplo, mocks, monitors, flows, APIs/especificaciones e historial del workspace no forman parte del workspace nativo exportado.
- Si Postman no devuelve ningún entorno utilizable, el archivo usa un entorno `DEV` vacío para cumplir el modelo de Ronda.

El script sigue exportando los JSON individuales de colecciones, entornos y globals además del archivo consolidado.

## Errores y límites

- Una API key inválida o sin permiso normalmente produce HTTP `401` o `403`. El listado inicial de colecciones y el de entornos detienen el script si la petición falla; `requests` muestra el error HTTP o de conexión. Las peticiones tienen un timeout de 30 segundos.
- Un ID incorrecto puede devolver HTTP `200` y una lista vacía para el endpoint de colecciones. Comprobá el ID copiado en Postman si aparece `Found 0 collections` inesperadamente.
- Si falla la descarga individual de una colección o entorno, el script muestra su código HTTP, continúa con los siguientes elementos y lo incluye como fallo en el resumen. Si globals falla, lo informa en el resumen, pero la ejecución no termina con un código de salida distinto de cero.
- La API puede responder `429` al alcanzar límites de uso. El script pausa 0,3 segundos entre las descargas individuales; un error en un listado inicial detiene la ejecución y un error en una descarga individual queda contado como fallo. Revisá el límite o el permiso del plan/cuenta si el problema persiste. Postman advierte que disponibilidad y límites pueden depender de región, plan y endpoint en su [referencia de API](https://learning.postman.com/api-docs/api-reference).
- El exportador cubre colecciones, entornos y globals de un workspace. No descarga otros elementos como APIs/especificaciones, mocks, monitors, documentos, flows o metadatos e historial del workspace. Por eso no sustituye una exportación completa de todos los datos de la cuenta de Postman.
- Los nombres se convierten a nombres de archivo seguros; nombres distintos que se conviertan al mismo texto pueden terminar escribiendo el mismo archivo. Revisá el directorio si hay nombres de colección o entorno muy similares.
