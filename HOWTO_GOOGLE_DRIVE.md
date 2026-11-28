# HowTo: usar Google Drive con Ronda

Ronda guarda una copia JSON del workspace en el Google Drive de la persona que autorizó el acceso. El archivo no se envía a un servidor de Ronda ni a Vercel.

## Requisitos y permisos

- Abrí Ronda desde una dirección HTTPS registrada como origen JavaScript autorizado en el cliente OAuth de Google. La versión abierta con doble clic (`file://`) conserva el guardado local, pero no puede completar el OAuth de Drive. Para desarrollo local, el origen `localhost` también debe estar registrado.
- Iniciá sesión en Google en el navegador. Al pulsar un botón de Drive, Google muestra la selección de cuenta y su propia pantalla de autorización; nunca escribas tu contraseña de Google dentro de Ronda.
- Ronda solicita el scope `https://www.googleapis.com/auth/drive.file`. Este permiso da acceso a los archivos que Ronda crea o que la persona abre/autoriza para la app, no a todo el Drive. La API de Google Drive debe estar habilitada para el proyecto OAuth. Si el consentimiento de la app está en modo Testing, la cuenta debe estar agregada como usuario de prueba.

Google documenta el alcance de [`drive.file`](https://developers.google.com/workspace/drive/api/guides/api-specific-auth), el [modelo de token OAuth para web](https://developers.google.com/identity/oauth2/web/guides/use-token-model) y la [configuración de un cliente web y sus orígenes autorizados](https://developers.google.com/identity/oauth2/web/guides/get-google-api-clientid).

## Conectar y guardar por primera vez

1. En Ronda, pulsá el icono multicolor de Google junto a `DEV · variables` o abrí `Espacio de trabajo → ⋯ → Google Drive…`.
2. Elegí **Conectar cuenta Google** y completá la autorización en la ventana de Google.
3. Pulsá **Guardar en Drive**. Si no hay una carpeta `Ronda` accesible para esta app, Ronda crea una en la raíz de Drive. Dentro guarda el archivo `Ronda/workspace.json`.
4. Volvé al panel para ver el estado de autorización y del archivo vinculado.

La búsqueda se limita a los archivos visibles con el permiso `drive.file`. Por eso, una carpeta llamada `Ronda` creada manualmente y nunca abierta/compartida con Ronda puede no aparecerle a la app; al guardar, podría crear otra carpeta accesible para ella. Si Ronda ve más de una carpeta `Ronda` o más de un `workspace.json` válido para la búsqueda, se detiene y pide resolver los duplicados en lugar de elegir uno al azar.

## Cargar en este navegador

1. Abrí el panel de Drive y pulsá **Cargar desde Drive**. Si no existe aún la carpeta o el archivo, Ronda informa que primero hay que guardarlo desde el navegador que tiene el workspace inicial.
2. Ronda valida que `workspace.json` tenga el formato de un workspace de Ronda.
3. Antes de importar, compara el número de colecciones local y remoto. Si Drive tiene menos, el aviso indica cuántas colecciones locales reemplazará. La confirmación también aclara que sustituye variables, entornos e historial; exportá el workspace local antes si querés conservarlo.

La asociación de este navegador guarda localmente el ID del archivo, su versión y la preferencia de auto-sync. La carga no reemplaza esos datos hasta que confirmes.

## Guardado manual, conflictos y auto-sync

**Guardar en Drive** crea la carpeta/archivo en el primer guardado. En los siguientes, Ronda compara el contador interno `version` del archivo de Drive; la hora local del navegador no decide cuál workspace es más nuevo. Si ese contador no está disponible, convierte `modifiedTime` RFC 3339 al instante UTC y compara la huella del JSON. Un contador distinto con el mismo contenido sincronizado actualiza la referencia y no genera un conflicto falso. Si el JSON remoto sí cambió, Ronda bloquea la escritura y muestra la revisión, fecha y cantidad de colecciones en ambos lados; conserva el workspace local. Si el workspace no cambió, no vuelve a subir el JSON.

Drive ofrece una casilla **Sincronizar cambios automáticamente**. Empieza deshabilitada y se habilita cuando este navegador tiene un archivo asociado. La preferencia está apagada al crear el archivo o al cargarlo; activala expresamente para sincronizar cambios locales mientras Ronda esté abierta y autorizada. Cada cambio local espera aproximadamente 1,4 segundos antes de intentar guardar. Cada intento vuelve a comparar la versión remota.

Al recargar o cerrar la pestaña, la preferencia seleccionada permanece en el almacenamiento local, pero el access token de Google —que dura poco— desaparece de memoria. Auto-sync queda sin autorización hasta que pulses **Conectar cuenta Google** y completes el flujo de Google otra vez. Si la preferencia seguía activada, reconectar intenta guardar el estado local luego de comprobar la versión. Si el token vence durante la sesión, reautorizá desde el panel.

La actualización de Drive no es un bloqueo transaccional entre dispositivos: dos guardados casi simultáneos podrían pasar la comprobación de versión antes de escribir. Exportá una copia local si necesitás una copia de seguridad adicional y evitá editar el mismo workspace en dos dispositivos a la vez.

## Errores frecuentes

- **No abre la autorización / origen no permitido:** abrí la versión HTTPS registrada en Google Cloud; revisá el origen exacto y el estado del consentimiento OAuth.
- **Google muestra acceso denegado:** comprobá que Drive API esté habilitada, que la app solicite `drive.file` y, si OAuth sigue en Testing, que tu cuenta esté agregada como test user.
- **401 / autorización vencida:** pulsá **Conectar cuenta Google** y autorizá de nuevo.
- **403:** revisá el permiso de Drive concedido y que la cuenta tenga acceso al archivo.
- **No hay workspace o carpeta:** guarda primero desde el navegador que tiene el workspace inicial.
- **Conflicto de Drive:** el JSON remoto cambió desde la última sincronización, así que no se guardó ni se reemplazó el workspace local. Revisá en el aviso la cantidad de colecciones de cada lado; exportá la copia local antes de cargar la remota.

La integración de Drive incluye operaciones manuales de guardar y cargar, además del auto-sync opcional descrito arriba. No realiza sincronización cuando la página está cerrada.
