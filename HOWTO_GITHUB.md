# HowTo: usar GitHub con Ronda

GitHub es un proveedor separado de Google Drive. Ronda guarda el workspace como JSON en un repositorio privado elegido por la persona usuaria. Esta integración usa operaciones manuales; no sincroniza en segundo plano.

## 1. Crear el repositorio privado

1. En tu cuenta personal de GitHub, creá un repositorio **privado** llamado exactamente `Ronda`.
2. Inicializalo con un README u otro commit para que exista una rama inicial.
3. Copiá la URL web del repositorio, con este formato: `https://github.com/tu-usuario/Ronda`.

No elijas el repositorio público `rlapitzondo/ronda`: contiene el código de Ronda y la app lo rechaza como destino. El destino de datos debe ser el repo privado `Ronda` de tu propia cuenta.

## 2. Crear un token fino de alcance mínimo

1. En GitHub, abrí [Fine-grained personal access tokens](https://github.com/settings/personal-access-tokens/new) e iniciá sesión si te lo pide.
2. Elegí tu cuenta como **Resource owner**.
3. En **Repository access**, seleccioná **Only select repositories** y elegí únicamente el repositorio privado que después vas a indicar por URL en Ronda. No selecciones otros repositorios.
4. Si aparece la opción de vencimiento, conviene elegir **No expiration** para no tener que renovar el token. Si GitHub o la política de tu cuenta obliga a fijar una fecha, elegí el plazo permitido; al vencer, tendrás que crear otro token y volver a pegarlo en Ronda.
5. En permisos del repositorio, asigná **Contents: Read and write**. Ronda también consulta metadatos y la lista de repositorios privados para verificar el dueño, privacidad y alcance del token; esas consultas requieren **Metadata: Read**, que GitHub incluye como permiso base del repositorio.
6. Generá el token y copialo. No uses un token classic, no lo pegues en una terminal ni lo guardes en un archivo, issue o captura. **Ronda nunca pide tu contraseña de GitHub.**

GitHub explica cómo limitar un [fine-grained token a repositorios seleccionados](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens). La API de listado requiere Metadata read y la API de archivos requiere Contents write: [repositorios](https://docs.github.com/en/rest/repos/repos?apiVersion=2022-11-28) y [contenidos](https://docs.github.com/en/rest/repos/contents?apiversion=2022-11-28).

## 3. Asociar el repo en Ronda

1. En Ronda, pulsá el icono de GitHub junto a `DEV · variables` o abrí `Espacio de trabajo → ⋯ → GitHub…`.
2. Pegá la URL del repositorio privado y el fine-grained token. La URL debe identificar el mismo y único repositorio que seleccionaste en **Repository access**.
3. Revisá el nombre/URL y marcá la casilla **Confirmo que verifiqué que el token fino está restringido solo al repositorio privado cuya URL ingresé arriba**. Este check aparece en la pantalla **Usar GitHub** y es obligatorio; marcálo solo después de comprobar el alcance en GitHub. Luego pulsá **Autorizar y asociar**.
4. Ronda verifica la identidad de la cuenta, que el repositorio indicado pertenezca a esa cuenta y sea privado, que tengas permiso de escritura, y que el token no tenga acceso a otros repositorios privados. Si falla alguna comprobación, corrige la URL, el tipo de repositorio o los permisos del token y volvé a intentarlo.

La app no guarda el token en `localStorage`, en Git ni en el archivo JSON: lo mantiene solo en memoria mientras la pestaña siga abierta. En el navegador persiste únicamente la referencia del repo, la rama y el SHA asociado. Después de recargar Ronda, pegá el token de nuevo y validá la asociación para recuperar acceso. GitHub señala que los fine-grained tokens tienen acceso de lectura a todos los repositorios públicos; Ronda nunca los usa como destino y rechaza expresamente el repo público de código.

## 4. Guardar y cargar el workspace

La ruta fija dentro del repositorio es `Ronda/workspace.json` (una carpeta `Ronda` y, dentro, el JSON `workspace.json`).

- **Guardar en GitHub**: el primer guardado crea el archivo. Cada escritura posterior crea un commit con un mensaje `Ronda: guardar workspace` y la fecha/hora. Si el archivo ya existe pero este navegador no tiene un SHA de referencia —por ejemplo, si acabás de asociarlo—, primero cargalo; Ronda no lo sobrescribe a ciegas.
- **Cargar desde GitHub**: descarga el JSON, verifica que sea un workspace Ronda y pide confirmación antes de reemplazar colecciones, variables, entornos e historial locales. Cancelar conserva el workspace actual.
- **Cambiar repo** borra la asociación local para validar otra URL. **Desconectar** elimina el token de esta pestaña y mantiene la referencia del repo.

Antes de guardar una versión existente, Ronda compara el SHA remoto con el último SHA que cargó o guardó. Si el remoto cambió, detiene el guardado y conserva la copia local; cargá la versión remota antes de seguir. El envío incluye el SHA esperado, y GitHub también puede rechazar una carrera concurrente con HTTP 409 o 422. Revisá y resolvé los cambios antes de reintentar.

## Errores y límites

- **401:** token inválido, revocado o vencido. Crea/revoca según corresponda y vuelve a validarlo en Ronda.
- **403:** el token no tiene `Contents: Read and write` o acceso al repo elegido; revisá el recurso propietario y los permisos.
- **404:** URL incorrecta, repo privado no seleccionado en el token o archivo/ruta aún inexistente. Si el archivo aún no existe, el primer **Guardar** lo crea.
- **Conflicto de SHA / 409 / 422:** el archivo remoto fue actualizado por otro navegador o por una edición directa. Cargá la versión actual antes de guardar otra vez.
- La API de contenidos ofrece todas sus funciones para archivos de hasta 1 MB. El lector de Ronda usa el contenido Base64 de esa API; workspaces grandes pueden no cargarse correctamente por encima de ese tamaño. Revisá el [límite documentado por GitHub](https://docs.github.com/en/rest/repos/contents?apiversion=2022-11-28#notes).

No hay auto-sync en GitHub. Guardá y cargá manualmente cuando lo necesites; después de recargar la página, autorizá de nuevo pegando el token. Revocá el token desde GitHub cuando ya no quieras que Ronda tenga acceso.
