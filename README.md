# Ronda HTML

**Versión actual:** 0.1.101

Ronda es un cliente liviano para crear y ejecutar solicitudes HTTP, organizar requests en colecciones y revisar responses. En un espacio nuevo se crea Catálogo API; una migración elimina la colección Autenticación predeterminada de versiones anteriores.

**Recomendado: [usar Ronda desde el sitio publicado](https://ronda.radargear.tech/).** Ese enlace apunta a la versión que Vercel sirve después de cada publicación, así todos acceden al mismo sitio actualizado sin descargar ni reemplazar archivos. El archivo independiente `index.html` también se puede abrir localmente para trabajar sin conexión o revisar cambios locales.

## Instalar como aplicación

Abrí [ronda.radargear.tech](https://ronda.radargear.tech/) y usá la opción **Instalar Ronda** del navegador para agregarla al escritorio o a la pantalla de inicio. La PWA guarda en caché únicamente la interfaz, el manifest y sus íconos; al tener conexión, consulta la versión más reciente del sitio. Si no hay Internet puede abrirse la interfaz almacenada, pero enviar requests y sincronizar con Google Drive requieren conexión. El workspace continúa guardándose en el almacenamiento local del navegador y la sincronización privada de Drive conserva la misma autorización y condiciones descritas abajo.

## Requisitos y ejecución

- Un navegador moderno con soporte para Fetch, `localStorage`, `structuredClone` y `AbortSignal.timeout`.
- Para el uso habitual, abrí [ronda.radargear.tech](https://ronda.radargear.tech/). Abrir `index.html` con doble clic (`file://`) permite usar las funciones locales, pero **Google Drive no funciona en ese modo**: Google rechaza la autorización porque `file://` no es un origen web autorizado. El cliente OAuth de Ronda está configurado para `https://ronda.radargear.tech`. Para probar Drive desde una copia local, servila desde un origen web local y agregá ese origen a los orígenes JavaScript autorizados del cliente OAuth en Google Cloud.
- La interfaz no requiere instalación de paquetes. El deploy de Vercel incluye una función Node.js pequeña para el gateway pasamanos; al abrir el HTML local no hay gateway y las APIs siguen sujetas a CORS.
- Al abrir la página, Ronda consulta el `index.html` de la rama `main` del repositorio público `rlapitzondo/ronda`. Si encuentra un número de versión superior al de esta copia, muestra un aviso con un enlace a GitHub. La comprobación requiere conexión a Internet; si falla, la aplicación sigue funcionando normalmente. No instala ni reemplaza archivos automáticamente. Al publicar cambios, incrementá `RONDA_VERSION` en `index.html`.
- La interfaz carga Google Identity Services para la autorización opcional de Drive y solicita Google Fonts por CSS; si no hay conexión, utiliza fuentes alternativas del sistema. El botón de apoyo carga una imagen de Cafecito desde su CDN.
- El mismo `index.html` puede abrirse en macOS, Windows y Linux.

## Funciones

- Colecciones y solicitudes con los métodos `GET`, `POST`, `PUT`, `PATCH`, `DELETE`, `HEAD`, `OPTIONS`, `TRACE` y `CONNECT`.
- El menú `⋯` junto al encabezado **Colecciones** permite **Agregar colección(es) desde JSON** para seleccionar varios archivos, **Importar Swagger / OpenAPI…** para crear una colección desde especificaciones Swagger 2.0 u OpenAPI 3.0, **Importar carpeta de colecciones…** para recorrer una carpeta y sus subcarpetas, o **Crear colección vacía**. El menú `⋯` de cada colección permite **Agregar Request**, **Ejecutar**, **Exportar JSON**, **Renombrar**, **Duplicar** y **Borrar**. Los nombres de colección no se repiten; borrar requiere confirmación y elimina sus solicitudes. También se puede borrar la última colección: Ronda avisa que el workspace quedará sin colecciones y permite luego crear o importar otra desde el menú de Colecciones. El Runner permite seleccionar solicitudes, ejecutar en modo funcional o de rendimiento, hacer varias iteraciones, programar una ejecución mientras Ronda siga abierta, establecer demoras y controlar logs, errores, respuestas, variables y envío de cookies del navegador. Cada solicitud tiene un menú `⋯` con **Renombrar**, **Borrar** y **Duplicar**. También se puede renombrar haciendo clic en la ruta superior. Los nombres no se pueden repetir dentro de una colección; las copias se insertan debajo de la original con `Copy` y un número si hace falta para mantener la unicidad.
- Cada request que abrís desde la colección mantiene su propia pestaña; podés alternar entre pestañas o cerrarlas sin reemplazar la actual. Un punto naranja indica cambios sin guardar y desaparece cuando guardás el request; al cerrar una pestaña modificada, Ronda pide confirmación antes de descartar los cambios.
- Edición de URL, parámetros de ruta (`:nombre`) y query params, headers, autenticación, body, scripts y ajustes por request. En Params, Ronda agrega una fila para cada segmento `:nombre` de la ruta; usa ese valor en la ruta y no lo duplica en la query. Desmarcar un parámetro de ruta omite ese segmento de la URL y envía la ruta resultante al servidor. Las filas repetidas de query se conservan como valores repetidos. Los espacios en valores de ruta y query se envían como `%20` y se muestran igual en el cURL. En Headers, `X-Ronda-Client` identifica Ronda y se envía como `Ronda/v0.1.101` por defecto; puede desactivarse o personalizarse. En el sitio publicado, el gateway lo reenvía sin requerir CORS; en acceso local directo, la API puede requerir permitirlo.
- Importación de espacios de trabajo Ronda completos desde JSON (reemplaza los datos actuales después de confirmar), colecciones JSON exportadas por Ronda o colecciones Postman, y documentos Swagger 2.0 y OpenAPI 3.0 en JSON (`.json`) o YAML (`.yaml`, `.yml`). Se crea un request por operación y se importan el servidor base, los parámetros de path/query/header, cuerpos y ejemplos/defaults compatibles. Se reconocen esquemas Basic, Bearer, OAuth2 y API Key; las credenciales se completan en Ronda. Si detecta SOAP por `SOAPAction`, `application/soap+xml` o un envelope SOAP, Ronda avisa antes de importar; no genera ni valida el envelope y puede requerir revisar URL, `Content-Type` y body XML. Las referencias externas no están habilitadas.
- Body sin contenido, texto o JSON, `multipart/form-data` con campos de texto y archivos, `application/x-www-form-urlencoded`, binario y GraphQL.
- Sincronización opcional del espacio completo con Google Drive desde `Espacio de trabajo → ⋯ → Google Drive…`; el archivo se guarda en `Ronda/workspace.json` de la cuenta conectada.
- Autenticación por solicitud: ninguna, Bearer, Basic Auth con usuario y contraseña separados, o API Key en header/query.
- Pestañas de respuesta para Body, Cookies, Headers y Variables; Body incluye un botón Copiar para llevar el contenido visible al portapapeles. Variables muestra una grilla por ámbito, valor y precedencia, con capturas al enviar (después del script previo) y luego del script de respuesta. Los resultados, el cURL y las variables capturadas se conservan por request durante la sesión; al volver a una solicitud se restaura su última ejecución. Limpiar borra también esas capturas.
- Variables globales, de entorno, de colección y locales; historial de solicitudes; paginación asistida; scripts previos y posteriores; visor Network y consola con panel inferior ocultable y ajustable en altura; lateral, panel cURL, división Network/detalle y paneles editor/Response ajustables mediante divisores arrastrables; vista previa en vivo del cURL del request configurado (sin ejecutar scripts ni enviar la petición); y descarga de respuestas a archivo.

## Apariencia

Ronda usa Google Analytics 4 únicamente en `https://ronda.radargear.tech` para medir visitas y uso general, incluida la ubicación aproximada y el dispositivo. La medición no se carga al abrir `index.html` localmente ni desde otros dominios.

El botón **Modo Claro/Modo Oscuro** de la barra superior alterna entre la apariencia oscura predeterminada y el tema claro. La preferencia se guarda en el almacenamiento local de ese navegador. Los enlaces adaptan su color al tema seleccionado para mantener el contraste.

## Colecciones y almacenamiento

La lista se muestra A–Z por defecto. Desde el menú ⋯ de Colecciones podés cambiarla a Z–A; la preferencia queda guardada en este navegador. Las colecciones nuevas aparecen en la posición que corresponde al orden seleccionado.

Ronda conserva una copia local del espacio en `localStorage`, bajo la clave `ronda.workspace.v2`; si el workspace supera el límite de ese almacenamiento, usa IndexedDB del mismo navegador. Desde `Espacio de trabajo → ⋯` podés importar, exportar o borrar esa copia. La importación valida el JSON y pide confirmación antes de reemplazar los datos del navegador actual. **Borrar espacio de trabajo** elimina los datos y deja una colección vacía para empezar; borrar la última colección es una acción distinta y puede dejar el workspace sin colecciones. El menú `Historial → ⋯` permite exportar el historial a JSON o borrarlo.

La opción **Google Drive…** pide consentimiento con el scope `drive.file` y guarda el espacio completo en `Ronda/workspace.json` dentro del Drive de cada usuario; no se envían datos a una cuenta central ni se almacenan en Vercel. El primer guardado crea el archivo; desde otro equipo elegí **Cargar desde Drive** antes de guardar. La carga muestra cuántas colecciones hay en cada lado y pide confirmación, especialmente si reemplaza un workspace grande por otro menor. Al guardar, Ronda usa la revisión interna del archivo de Drive; si no está disponible, convierte `modifiedTime` RFC 3339 respetando su zona horaria y compara también el contenido. Un cambio de revisión sin cambios en el JSON no causa un conflicto falso; si Drive sí tiene otro workspace, el mensaje muestra revisiones, fecha y cantidades y conserva ambas copias. El auto-sync empieza apagado y se puede activar desde el panel; funciona mientras Ronda siga abierta y autorizada. Si el token vence o se cierra la pestaña, reconectá desde el botón.


Ronda conserva en este navegador el ID y la versión de Drive asociada, pero no el access token ni un refresh token. El token se mantiene solo en memoria y vence; por eso el navegador debe permanecer abierto para el auto-sync y se requiere reconexión tras cerrar o vencer sesión. Antes de una actualización, Ronda consulta la versión del archivo y bloquea el guardado si detecta cambios remotos, preservando la copia local. La API web de Drive no ofrece aquí un bloqueo transaccional documentado para dos guardados que ocurran exactamente al mismo tiempo; en esa carrera estrecha, un backend con coordinación sería necesario para garantizar exclusión mutua. Exportá JSON como copia de seguridad adicional.

No hay un límite fijo de colecciones definido por la aplicación. El límite efectivo depende del almacenamiento disponible para el navegador y del tamaño total de los datos. Como las credenciales se guardan en texto legible y sin cifrado en `localStorage`, usá este piloto solo en un perfil confiable y evitá guardar secretos de producción. El historial y el panel Network/Consola son locales; los paneles Network y Consola se mantienen en memoria durante la sesión.

## Variables

Administrá variables con el botón del entorno y seleccioná el ámbito correspondiente:

- **Globales**: disponibles para todas las colecciones.
- **Entorno**: pertenecen al entorno activo, por ejemplo DEV o PROD.
- **Colección**: pertenecen a una colección y se administran desde el editor de variables, seleccionando el ámbito **Colección** y la colección objetivo. No se asignan a un request.
- **Locales**: temporales para la solicitud activa.

Usá `{{nombre}}` en URL, parámetros, headers, cuerpos y autenticación. Si un mismo nombre está definido en varios ámbitos, prevalece la variable de **colección**, luego la de **entorno**, después la **local** y finalmente la **global**. Para mantener valores distintos, usá nombres distintos. Los valores vacíos, en blanco o `null` se ignoran y se busca el siguiente ámbito con un valor disponible; la pestaña Variables marca el ámbito efectivo con **Sí**. Al pasar el cursor sobre un campo de URL o del request que contiene `{{nombre}}`, Ronda muestra el valor efectivo y su ámbito.

### Ejemplo: token Basic y Bearer

1. En el request `POST` que obtiene el token, elegí **Basic Auth** y cargá usuario y contraseña en campos separados.
2. En **Scripts**, habilitá el script posterior a la respuesta y guardá el token en una variable de colección:

   ```javascript
   const data = pm.response.json();
   pm.collectionVariables.set('token', data.access_token);
   ```

3. En el request protegido, elegí **Bearer Token** y escribí `{{token}}` en el campo Token. Al enviar, Ronda resuelve la variable y genera el header `Authorization: Bearer …`.

### Ejemplos de scripts posteriores

En la pestaña **Scripts**, los scripts se ejecutan automáticamente al enviar si el campo correspondiente contiene código; si está vacío, no se ejecuta. Ejecutá solo scripts de fuentes confiables. Para comprobar HTTP 200 y capturar `Code` si el status no fue 200:

```javascript
if (pm.response.code === 200) {
  console.log('Request exitoso: HTTP 200');
} else {
  console.log('Error HTTP:', pm.response.code);
  const body = pm.response.json();
  if (body && body.Code !== undefined && body.Code !== null) {
    pm.collectionVariables.set('errorCode', body.Code);
    console.log('Code del error:', body.Code);
  }
}
```

Para borrar una variable de los ámbitos persistentes y vaciar la variable local temporal:

```javascript
const name = 'errorCode';
pm.globals.unset(name);
pm.environment.unset(name);
pm.collectionVariables.unset(name);
pm.variables.set(name, '');
```

`pm.response.code` es el status HTTP y `body.Code` es un campo del JSON. Para borrar en un solo ámbito, ejecutá únicamente su línea `unset`. La variable local se ignora al quedar vacía y se descarta al terminar el request. Estos ejemplos requieren una respuesta; si el envío termina por timeout, el script posterior no se ejecuta.

La migración desde el formato anterior lleva la autenticación guardada a cada request que la utilizaba y elimina el catálogo de perfiles compartidos. Para los requests `GET` cuyo nombre o URL contiene `/descargas/denuncias`, la migración inicial selecciona Bearer `{{token}}`. La migración se ejecuta una sola vez por espacio de trabajo.

## Body y archivos

En **Body** elegí el formato según lo que espera la API. El JSON se muestra con colores por tipo de dato y señala en rojo la línea del error cuando el contenido no es válido, tanto al editar el request como al revisar el response. Para `multipart/form-data`, seleccioná nuevamente los archivos al abrir la sesión: el navegador no persiste el contenido seleccionado. Para respuestas descargables, usá **Guardar respuesta**; el navegador solicitará guardar el archivo.

## Paginación

El panel de paginación ayuda con parámetros `page`/`limit` y `offset`/`limit`. Actualiza la URL para la página seleccionada y conserva el dominio de URLs absolutas, los demás parámetros y el fragmento. Para `offset`, el salto usa el `limit` configurado (o 20 si no hay uno válido). El piloto no sigue automáticamente cursores ni enlaces `Link` devueltos por una API; configurá esos valores manualmente o con scripts.

## Scripts

Los scripts pre-request y post-response se guardan por request y se ejecutan automáticamente al enviar cuando tienen código ejecutable. Las líneas cuyo primer contenido es `//` se muestran en gris; si el cajón contiene solo líneas comentadas o espacios, no se ejecuta. Ronda los ejecuta en un `iframe` aislado con sandbox y una política de contenido que bloquea conexiones de red. El script puede leer y cambiar los ámbitos de variables expuestos por la API `pm` de Ronda, y puede escribir logs y pruebas.

La ejecución de código arbitrario siempre requiere cuidado. Habilitá únicamente scripts que revisaste y entendés; un script habilitado puede alterar variables y solicitudes dentro de Ronda. La consola no debe usarse para copiar secretos en capturas o registros compartidos.

## Solicitudes, CORS y límites del navegador

En `https://ronda.radargear.tech`, las solicitudes HTTP y HTTPS a cualquier destino pasan por un gateway pasamanos de Vercel. Reenvía método, URL, headers y body, y devuelve status y respuesta para que el navegador no quede bloqueado por el CORS del servidor de destino. Ronda no define un tamaño máximo de body ni un timeout adicional en el gateway. Vercel impone límites propios: hasta 4.5 MB para body de request y response; duración máxima de función de 60 segundos en Hobby y hasta 300 segundos en Pro/Enterprise. Esta función solicita 300 segundos; Vercel lo aplicará según el plan del proyecto. El timeout individual que esté configurado en Settings del request también sigue aplicando en el navegador. Consultá los [límites de Vercel Functions](https://vercel.com/docs/functions/limitations). No se reenvían cookies del perfil de navegador ni headers de transporte; un header `Cookie` escrito explícitamente en Ronda se pasa al destino y no se guarda. Las respuestas `Set-Cookie` no se aplican al navegador. En `file://`, localhost y otros dominios, Ronda envía directo y CORS sigue aplicando. El cURL sigue apuntando al destino original; si la API responde 404, Ronda muestra ese status y su respuesta.

El panel Network muestra hasta 100 requests de la sesión y cuenta cada intento, incluso si falla; el contador aparece entre paréntesis. Al seleccionar una fila podés inspeccionar headers y body del request y del response. Consola muestra eventos, errores y logs de scripts con hora; no es la vista del body crudo. Conserva hasta 300 líneas. **Limpiar** vacía esos paneles y la respuesta/cURL visible, sin borrar colecciones ni historial. El cURL queda acoplado como panel derecho que reduce el ancho del editor y se abre/cierra con el botón **Ver cURL**. El indicador **Heap JS** aparece solo cuando el navegador expone ese dato. El cURL incluye URL, headers y posiblemente credenciales o tokens: tratá el comando como información secreta.

## Revisión de dependencias y seguridad

No hay manifiesto de paquetes. El parser YAML js-yaml 5.5.0 está integrado en `index.html`; no se descarga al importar y también funciona con la interfaz PWA en caché. Su licencia MIT está incluida en [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Google Identity Services se carga desde Google para la autorización de Drive; también se usan Google Fonts por CSS y la imagen alojada en el CDN de Cafecito. Un análisis estático del archivo no reemplaza un escaneo de CVE de dependencias ni una auditoría de seguridad completa; no hay un inventario de paquetes instalados que permita ejecutar un análisis de vulnerabilidades de dependencias.

Las principales precauciones del piloto son el almacenamiento local sin cifrado, la exposición de secretos en el cURL/Network y la pestaña Variables de respuesta (que muestra valores completos), además de la ejecución de scripts que el usuario habilite. Si un token o contraseña real quedó visible en una captura compartida, revocalo o rotalo.

## Exportar un workspace de Postman

El script de ejemplo exporta colecciones, entornos y variables globales de un workspace. Además de los JSON individuales, genera `ronda-workspace.json` con todas las colecciones y variables compatibles, listo para importar una sola vez desde **Espacio de trabajo → ⋯ → Importar espacio de trabajo…**. Seguí la [guía de exportación de Postman](EXPORTAR_POSTMAN.md) para generar la API key, preparar Python, ejecutar la exportación y conocer las transformaciones y límites.

## Guías de sincronización

- [HowTo: usar Google Drive](HOWTO_GOOGLE_DRIVE.md)

## Licencia

Este proyecto se publica bajo la licencia [Apache 2.0](LICENSE). Permite usar, modificar, redistribuir y vender copias o derivados, con las condiciones de conservar los avisos correspondientes y distribuir una copia de la licencia. Incluye una concesión explícita de patentes de quienes contribuyen, según los términos incluidos en `LICENSE`.

