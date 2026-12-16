# Dorico-Ableton Bridge

*[Versión en español más abajo](#espanol)*

Make **Ableton Live follow Dorico** on a Mac. Press play in Dorico and Live starts at the same bar and tempo, following your score's accelerandos, ritardandos and time signature changes. Every time you save in Dorico, Live catches up by itself.

## What it does

- **Play, stop and position:** press play in Dorico and Live starts at the same bar. Stop Dorico and Live stops.
- **Tempo:** Live follows every tempo change in Dorico, including gradual ones (accel., rit.), fermatas and repeats.
- **Time signatures in Live:** Dorico's time signature changes (3/4, 6/8…) appear in the ruler of Live's Arrangement. Change them in Dorico and Live updates when you save.
- **Automatic:** you only have to save in Dorico (Cmd+S). If something can't be done automatically, a notification tells you what to do.

## What you need

- A **Mac** (tested on macOS 26).
- **Dorico 6** (tested with Dorico Pro 6), in English.
- **Ableton Live 11** (tested with Live 11.3 Suite), in English.
- About 30 minutes for the one-time setup.

---

## Setup (once)

### Step 1 · Install the tools

Dorico-Ableton Bridge is built on your own Mac. You need three free programs.

1. **Xcode:** find it in the App Store and install it (it takes a while). Open it **once** so it finishes installing, accept what it asks and quit it.
2. Open the **Terminal** app: press Cmd+Space, type `Terminal` and press Return. You'll paste this guide's commands there: paste each one and press Return.
3. **Homebrew**, to install the rest: paste this command and follow what it says. It asks for your Mac password; nothing shows while you type it, which is normal.
   ```bash
   /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
   ```
   When it finishes, Homebrew shows a few lines under "Next steps" to add it to the Terminal: copy and run them.
4. **CMake and uv:**
   ```bash
   brew install cmake uv
   ```

### Step 2 · Download Dorico-Ableton Bridge

On the project page, [github.com/bernatcs/dorico-ableton-bridge](https://github.com/bernatcs/dorico-ableton-bridge), click the green **Code → Download ZIP** button. Unzip it, rename the folder to `dorico-ableton-bridge` if it's called something else (for example `dorico-ableton-bridge-main`), and move it to **Documents**.

Then, in the Terminal, go into the folder:

```bash
cd ~/Documents/dorico-ableton-bridge
```

> Every command in this guide runs inside this folder. If you close the Terminal, type this line again before going on.

### Step 3 · Build and install the plugin

```bash
cmake -B build -G Xcode
cmake --build build --config Release --target DoricoAbletonBridge_VST3
```

The first time takes several minutes, because it downloads JUCE, the audio library the plugin is built on. It ends with `** BUILD SUCCEEDED **`. The plugin is installed in `~/Library/Audio/Plug-Ins/VST3/Dorico-Ableton Bridge.vst3`.

### Step 4 · Install the Ableton script

This script lets Dorico-Ableton Bridge put the time signatures into Live.

```bash
mkdir -p ~/Music/Ableton/User\ Library/Remote\ Scripts
ln -s "$PWD/ableton/DoricoAbletonBridge" ~/Music/Ableton/User\ Library/Remote\ Scripts/DoricoAbletonBridge
```

Don't move the `dorico-ableton-bridge` folder afterwards: Live looks for it there. If you move it, repeat this step.

### Step 5 · Add the plugin in Dorico

1. If Dorico was open, quit and reopen it so it finds the new plugin.
2. Open your project and go to **Play** mode.
3. In the **VST and MIDI** panel on the left, click **+** to add a VST instrument and choose **Dorico-Ableton Bridge**. It's in the "dorico-ableton-bridge" vendor folder.
4. Add an instrument to the project just for this, one you'll never write notes in. In the **Track Inspector**, assign it to **Dorico-Ableton Bridge**. Then hide it so it doesn't show in the score: select it from the beginning and use **Manual Staff Visibility → Hide**. The plugin makes no sound: it only sends the clock.
5. Save the project. The plugin is saved with it, so you don't have to add it again.

### Step 6 · Set up Ableton Live

Keep **Dorico open with the plugin loaded**: the "Dorico-Ableton Bridge" MIDI port only exists while it is.

1. If Live was open, quit and reopen it so it loads the script.
2. Open **Live → Settings… → Link/Tempo/MIDI**.
3. In the **MIDI** table, on a free row:
   - **Control Surface:** `DoricoAbletonBridge`
   - **Input:** `None`
   - **Output:** `None`
4. Further down, under **MIDI Ports**, find the **In: Dorico-Ableton Bridge** row and tick **Sync**.
   - If other inputs have **Sync** on (IAC Driver, Network…) and you don't use them for syncing, turn them off so Live doesn't get two clocks.
5. In the **Look/Feel** tab, click **Restore** next to **"Don't Show Again" Warnings**. This way Live asks whether to import the time signatures, and Dorico-Ableton Bridge can answer.
6. Close the settings window.
7. In Live's main window, top left, click **EXT** (it turns yellow). Live then obeys Dorico's clock.
8. Save the Live set (Cmd+S). EXT is saved with the set.

### Step 7 · First start and permissions

The plugin works with a **helper**, a small program that watches Dorico. Every time you save, it takes the tempo map and time signatures from Dorico and passes them to the plugin and to Live. **The plugin starts it** when Dorico loads it, and it quits by itself when Dorico quits. There's nothing else to open.

The first time, it needs permissions:

1. Open **Live**, then your **Dorico** project.
2. **Dorico** asks whether to allow the "dorico-ableton-bridge" connection: accept it.
3. macOS asks whether **Dorico** can control **System Events**, and later **Live**: answer **Allow**. The prompt's text talks about the eLicenser: that's Dorico's generic explanation, unrelated to this.
4. Give Dorico the **Accessibility** permission, because the helper presses buttons in Dorico and Live. macOS doesn't ask for this one: go to **System Settings → Privacy & Security → Accessibility**. If **Dorico 6** is in the list, turn it on. If not, click **+**, choose **Applications → Dorico 6** and turn it on.
5. Quit Dorico and open your project again, so the helper starts with the permissions.
6. Within a few seconds Live comes to the front, imports the time signatures and hands you back to Dorico. Live gets an empty MIDI track called **Dorico-Ableton Bridge**. **Don't delete it**: the helper uses it every time. Save the Live set.

Done. Now press play in Dorico: Live should start at the same bar and follow the tempo.

---

## Everyday use

1. Open **Ableton Live** with your set and **Dorico** with your project.
2. Compose as usual. When you change tempos, time signatures or the structure, **save (Cmd+S)**:
   - The tempo updates in 2 or 3 seconds. You'll see Dorico's export dialog open and close by itself.
   - If the time signatures changed, Live comes to the front for about 5 seconds, imports them and hands you back to Dorico. **Don't type during that time.**
3. Press **play in Dorico**: Live follows. Always start and stop from Dorico.

If you save while Dorico is playing, the helper waits until you stop to update.

The helper logs what it does to `~/Library/Logs/DoricoAbletonBridge-helper.log`. You can also run it by hand in the Terminal, inside the project folder, to watch it live: `uv run helper/dorico_ableton_bridge_helper.py`. If the plugin already started it, it says "Already running".

---

## Troubleshooting

| Problem | What to do |
|---|---|
| Live doesn't move when Dorico plays | Check that **EXT** is yellow in Live and that **In: Dorico-Ableton Bridge** has **Sync** ticked in *Settings → Link/Tempo/MIDI*. They can get switched off if Live was reopened without saving or Dorico was closed when Live started. |
| **In: Dorico-Ableton Bridge** isn't in Live's settings | Dorico must be open with the plugin loaded in Play mode (step 5). |
| I can't find Dorico-Ableton Bridge in Dorico | Check that step 3 ended with `BUILD SUCCEEDED` and that `~/Library/Audio/Plug-Ins/VST3/Dorico-Ableton Bridge.vst3` exists. Restart Dorico. |
| Live is slightly ahead or behind | In *Settings → Link/Tempo/MIDI*, expand **In: Dorico-Ableton Bridge** (triangle) and adjust **MIDI Clock Sync Delay**. |
| Live's tempo doesn't change after editing in Dorico | You must **save** in Dorico. Check `~/Library/Logs/DoricoAbletonBridge-helper.log` for "Tempo map updated". If nothing is there, check that the project folder hasn't moved since you built it: the plugin looks for the helper there. If you moved it, repeat steps 3 and 4. |
| Notification "Compases sin pasar a Live (elige DoricoAbletonBridge…)" | Step 6.3 is missing, or Live wasn't restarted after step 4. |
| Notification "Compases sin pasar a Live (Live está sonando)" | You saved while Live was playing. The next save fixes it, or import the file by hand (next row). |
| Notification "No he podido pasar los compases a Live" | Import by hand: in Live, click bar 1 of the **Dorico-Ableton Bridge** track, use **Create → Import MIDI File…**, choose `~/Music/Dorico-Ableton Bridge/<project> - tempo y compases.mid`, answer **Yes** and delete the clip that appears. |
| Live doesn't ask about importing tempo and time signatures | Repeat step 6.5 (**Restore** in Look/Feel). |
| A Dorico or Live dialog stays open | Press Escape or Cancel. The next save tries again. |
| The helper doesn't press OK in Dorico or import into Live | **Dorico 6** is missing the Accessibility permission (step 7.4). The log says "osascript is not allowed assistive access". After granting it, restart Dorico. |
| No notifications appear | *System Settings → Notifications → Script Editor*: allow them. |

The notifications are in Spanish.

---

## Limits

- Only the project's **first flow** is used.
- Dorico and Live must be **in English**: the helper presses their buttons and menus by name ("OK", "Create", "Yes").
- Tempo reaches Live when you **save**, not while you edit.
- Each save rewrites a MIDI file in a "Flows from…" folder next to your Dorico project. It's Dorico's export folder and you can ignore it.
- **Rehearsal marks** are not passed to Live: Dorico doesn't give their real position when there are repeats.
- Tested only with Dorico 6 and Live 11 on macOS.

## How it works

- **VST3 plugin "Dorico-Ableton Bridge"** (`src/`):
  - Dorico gives plugins a fixed tempo, but it does give play, stop and the real time in seconds.
  - The plugin turns those seconds into bar and tempo using the piece's tempo map.
  - Through its own MIDI port it sends what Live understands: Song Position Pointer, Continue, MIDI Clock (24 per quarter note) and Stop.
- **Helper** (`helper/dorico_ableton_bridge_helper.py`):
  - The plugin starts it in the background with `uv` when it loads, and it quits when Dorico quits. Only one copy runs at a time.
  - On each save, it uses Dorico's Remote Control API to run *File → Export → Tempo Track* and presses OK.
  - It leaves the map in `~/Library/Application Support/Dorico-Ableton Bridge/tempo.mid`, which the plugin reloads by itself.
  - It also makes a copy for Live in `~/Music/Dorico-Ableton Bridge/` with one long note, because Live only imports a MIDI file's tempo if a note spans it.
- **Live script** (`ableton/DoricoAbletonBridge/`):
  - Live 11 scripts can't create time signature changes.
  - So the script prepares the "Dorico-Ableton Bridge" track at bar 1, and the helper runs *Create → Import MIDI File* and answers **Yes**.
  - The script then checks the clip and deletes it. Live's time signatures are replaced by Dorico's.

## For developers

Clock and tempo map tests:

```bash
cmake --build build --config Debug --target DoricoAbletonBridgeTests
./build/DoricoAbletonBridgeTests_artefacts/Debug/DoricoAbletonBridgeTests
```

`DoricoAbletonBridgeHostCheck` loads the built VST3 and fakes Dorico in real time. Use it with `DORICO_ABLETON_BRIDGE_PORT="Clock Test"` if Dorico already has the plugin open. If the file `~/Library/Logs/DoricoAbletonBridge.log` exists, the plugin writes to it what it receives from Dorico.

## License

[AGPL-3.0](LICENSE). Built with [JUCE](https://juce.com), used under its AGPLv3 option.

---

<a id="espanol"></a>

# Dorico-Ableton Bridge (español)

Haz que **Ableton Live siga a Dorico** en un Mac: le das al play en Dorico y Live arranca en el mismo compás, al mismo tempo, siguiendo los accelerandos, ritardandos y cambios de compás de tu partitura. Mientras compones, cada vez que guardas en Dorico, Live se pone al día solo.

## Qué hace

- **Play, stop y posición:** al darle al play en Dorico, Live arranca en el mismo compás. Al parar Dorico, Live para.
- **Tempo:** Live sigue cada cambio de tempo de Dorico, también los graduales (accel., rit.), los calderones y las repeticiones.
- **Compases en Live:** los cambios de compás de Dorico (3/4, 6/8…) aparecen en la regla del Arrangement de Live. Si los cambias en Dorico, Live los cambia al guardar.
- **Automático:** solo tienes que guardar en Dorico (Cmd+S). Si algo no se puede hacer solo, una notificación te dice qué hacer.

## Qué necesitas

- Un **Mac** (probado con macOS 26).
- **Dorico 6** (probado con Dorico Pro 6), en inglés.
- **Ableton Live 11** (probado con Live 11.3 Suite), en inglés.
- Unos 30 minutos para la instalación, que se hace una sola vez.

---

## Instalación (una sola vez)

### Paso 1 · Instala las herramientas

Dorico-Ableton Bridge se compila en tu propio Mac. Hacen falta tres programas gratuitos.

1. **Xcode:** búscalo en la App Store e instálalo (tarda un rato). Ábrelo **una vez** para que termine de instalarse, acepta lo que te pida y ciérralo.
2. Abre la app **Terminal**: pulsa Cmd+Espacio, escribe `Terminal` y pulsa Intro. Ahí pegarás los comandos de esta guía: pega cada uno y pulsa Intro.
3. **Homebrew**, para instalar lo demás: pega este comando y sigue lo que te diga. Te pedirá la contraseña del Mac; al escribirla no se ve nada, es normal.
   ```bash
   /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
   ```
   Al terminar, Homebrew muestra unas líneas en «Next steps» para añadirlo a la Terminal: cópialas y ejecútalas.
4. **CMake y uv:**
   ```bash
   brew install cmake uv
   ```

### Paso 2 · Descarga Dorico-Ableton Bridge

En la página del proyecto, [github.com/bernatcs/dorico-ableton-bridge](https://github.com/bernatcs/dorico-ableton-bridge), pulsa el botón verde **Code → Download ZIP**. Descomprímelo, cambia el nombre de la carpeta a `dorico-ableton-bridge` si se llama distinto (por ejemplo `dorico-ableton-bridge-main`) y muévela a **Documentos**.

Después, en la Terminal, entra en la carpeta:

```bash
cd ~/Documents/dorico-ableton-bridge
```

> Todos los comandos de esta guía se ejecutan dentro de esta carpeta. Si cierras la Terminal, vuelve a escribir esta línea antes de seguir.

### Paso 3 · Compila e instala el plugin

```bash
cmake -B build -G Xcode
cmake --build build --config Release --target DoricoAbletonBridge_VST3
```

La primera vez tarda varios minutos, porque descarga JUCE, la librería de audio en la que se basa el plugin. Termina con `** BUILD SUCCEEDED **`. El plugin queda instalado en `~/Library/Audio/Plug-Ins/VST3/Dorico-Ableton Bridge.vst3`.

### Paso 4 · Instala el script de Ableton

Este script permite que Dorico-Ableton Bridge ponga los compases en Live.

```bash
mkdir -p ~/Music/Ableton/User\ Library/Remote\ Scripts
ln -s "$PWD/ableton/DoricoAbletonBridge" ~/Music/Ableton/User\ Library/Remote\ Scripts/DoricoAbletonBridge
```

No muevas después la carpeta `dorico-ableton-bridge`: Live la busca en este sitio. Si la mueves, repite este paso.

### Paso 5 · Pon el plugin en Dorico

1. Si Dorico estaba abierto, ciérralo y vuelve a abrirlo, para que encuentre el plugin nuevo.
2. Abre tu proyecto y ve al modo **Play** (Reproducir).
3. En el panel de la izquierda, **VST and MIDI**, pulsa **+** para añadir un instrumento VST y elige **Dorico-Ableton Bridge**. Está en la carpeta del fabricante «dorico-ableton-bridge».
4. Añade al proyecto un instrumento solo para esto, en el que no escribirás ninguna nota. En el **Track Inspector**, asócialo a **Dorico-Ableton Bridge**. Después ocúltalo para que no aparezca en la partitura: selecciónalo desde el principio y usa **Manual Staff Visibility → Hide**. El plugin no suena: solo envía el reloj.
5. Guarda el proyecto. El plugin queda guardado en él y no hay que volver a añadirlo.

### Paso 6 · Prepara Ableton Live

Deja **Dorico abierto con el plugin puesto**: el puerto MIDI «Dorico-Ableton Bridge» solo existe mientras tanto.

1. Si Live estaba abierto, ciérralo y vuelve a abrirlo, para que cargue el script.
2. Abre **Live → Settings… → Link/Tempo/MIDI**.
3. En la tabla **MIDI**, en una fila libre:
   - **Control Surface:** `DoricoAbletonBridge`
   - **Input:** `None`
   - **Output:** `None`
4. Más abajo, en **MIDI Ports**, busca la fila **In: Dorico-Ableton Bridge** y activa la casilla **Sync**.
   - Si hay otras entradas con **Sync** activado (IAC Driver, Network…) y no las usas para sincronizar, desactívalas, para que Live no reciba dos relojes.
5. En la pestaña **Look/Feel**, pulsa **Restore** junto a **"Don't Show Again" Warnings**. Así Live preguntará si quieres importar los compases, y Dorico-Ableton Bridge podrá contestar.
6. Cierra la ventana de ajustes.
7. En la ventana principal de Live, arriba a la izquierda, pulsa **EXT** (se pone amarillo). Así Live obedece al reloj de Dorico.
8. Guarda el set de Live (Cmd+S). EXT se guarda con el set.

### Paso 7 · Primer arranque y permisos

Junto al plugin trabaja un **ayudante**, un pequeño programa que vigila Dorico: cada vez que guardas, saca de Dorico el mapa de tempo y los compases y los pasa al plugin y a Live. **Lo arranca el propio plugin** cuando Dorico lo carga, y se cierra solo al cerrar Dorico. No hay que abrir nada más.

La primera vez hay que darle permisos:

1. Abre **Live** y luego tu proyecto de **Dorico**.
2. **Dorico** te preguntará si permites la conexión de «dorico-ableton-bridge»: acéptala.
3. macOS preguntará si **Dorico** puede controlar **System Events**, y más adelante **Live**: contesta **Permitir**. El texto del aviso habla del eLicenser: es la explicación genérica de Dorico, no tiene que ver con esto.
4. Da a Dorico el permiso de **Accesibilidad**, porque el ayudante pulsa botones en Dorico y Live. Este no lo pide solo: ve a **Ajustes del Sistema → Privacidad y seguridad → Accesibilidad**. Si **Dorico 6** está en la lista, actívalo. Si no, pulsa **+**, elige **Aplicaciones → Dorico 6** y actívalo.
5. Cierra Dorico y vuelve a abrir tu proyecto, para que el ayudante arranque ya con los permisos.
6. En unos segundos verás que Live se pone delante, importa los compases y te devuelve a Dorico. En Live aparecerá una pista MIDI vacía llamada **Dorico-Ableton Bridge**. **No la borres**: el ayudante la usa cada vez. Guarda el set de Live.

Listo. Ahora dale al play en Dorico: Live tiene que arrancar en el mismo compás y seguir el tempo.

---

## Uso diario

1. Abre **Ableton Live** con tu set y **Dorico** con tu proyecto.
2. Compón con normalidad. Cuando cambies tempos, compases o la estructura, **guarda (Cmd+S)**:
   - El tempo se actualiza en 2 o 3 segundos. Verás el diálogo de exportación de Dorico aparecer y cerrarse solo.
   - Si han cambiado los compases, Live se pone delante unos 5 segundos, los importa y te devuelve a Dorico. **No toques el teclado mientras tanto.**
3. Dale al **play en Dorico**: Live le sigue. Controla siempre el play y el stop desde Dorico.

Si guardas mientras Dorico está reproduciendo, el ayudante espera a que pares para actualizar.

Lo que hace el ayudante queda apuntado en `~/Library/Logs/DoricoAbletonBridge-helper.log`. También puedes lanzarlo a mano desde la Terminal, dentro de la carpeta del proyecto, para verlo en directo: `uv run helper/dorico_ableton_bridge_helper.py`. Si el plugin ya lo arrancó, dirá «Already running».

---

## Si algo no funciona

| Qué pasa | Qué hacer |
|---|---|
| Live no se mueve al darle al play en Dorico | Comprueba que **EXT** está en amarillo en Live y que **In: Dorico-Ableton Bridge** tiene **Sync** activado en *Settings → Link/Tempo/MIDI*. Se pueden desactivar si Live se reabrió sin guardar o si Dorico estaba cerrado al abrir Live. |
| No aparece **In: Dorico-Ableton Bridge** en los ajustes de Live | Dorico tiene que estar abierto con el plugin puesto en el modo Play (paso 5). |
| No encuentro Dorico-Ableton Bridge en Dorico | Comprueba que el paso 3 acabó con `BUILD SUCCEEDED` y que existe `~/Library/Audio/Plug-Ins/VST3/Dorico-Ableton Bridge.vst3`. Reinicia Dorico. |
| Live va un poco adelantado o atrasado | En *Settings → Link/Tempo/MIDI*, despliega **In: Dorico-Ableton Bridge** (triángulo) y ajusta **MIDI Clock Sync Delay**. |
| El tempo de Live no cambia tras editar en Dorico | Tienes que **guardar** en Dorico. Mira en `~/Library/Logs/DoricoAbletonBridge-helper.log` si sale «Tempo map updated». Si no sale nada, comprueba que la carpeta del proyecto no se ha movido desde que compilaste: el plugin busca el ayudante allí. Si la moviste, repite los pasos 3 y 4. |
| Notificación «Compases sin pasar a Live (elige DoricoAbletonBridge…)» | Falta el paso 6.3, o Live no se reinició después del paso 4. |
| Notificación «Compases sin pasar a Live (Live está sonando)» | Se guardó con Live sonando. Se arreglará en el siguiente guardado, o importa el archivo a mano (fila siguiente). |
| Notificación «No he podido pasar los compases a Live» | Importa a mano: en Live, haz clic en el compás 1 de la pista **Dorico-Ableton Bridge**, usa **Create → Import MIDI File…**, elige `~/Music/Dorico-Ableton Bridge/<proyecto> - tempo y compases.mid`, contesta **Yes** y borra el clip que aparece. |
| Live no pregunta si importar tempo y compás | Repite el paso 6.5 (**Restore** en Look/Feel). |
| Se queda abierto un diálogo de Dorico o de Live | Pulsa Escape o Cancel. El siguiente guardado lo volverá a intentar. |
| El ayudante no pulsa OK en Dorico ni importa en Live | Falta el permiso de Accesibilidad para **Dorico 6** (paso 7.4). En el registro sale «osascript is not allowed assistive access». Después de darlo, reinicia Dorico. |
| No salen las notificaciones | *Ajustes del Sistema → Notificaciones → Script Editor*: actívalas. |

---

## Límites

- Solo se usa el **primer flow** del proyecto.
- Dorico y Live tienen que estar **en inglés**: el ayudante pulsa sus botones y menús por el nombre («OK», «Create», «Yes»).
- El tempo llega a Live al **guardar**, no mientras editas.
- Cada guardado reescribe un MIDI en una carpeta «Flows from…» junto a tu proyecto de Dorico. Es la carpeta de exportación de Dorico y puedes ignorarla.
- Las **rehearsal marks** no pasan a Live: Dorico no da su posición real cuando hay repeticiones.
- Probado solo con Dorico 6 y Live 11 en macOS.

## Cómo funciona por dentro

- **Plugin VST3 «Dorico-Ableton Bridge»** (`src/`):
  - Dorico pasa a los plugins un tempo fijo, pero sí el play, el stop y el tiempo real en segundos.
  - El plugin convierte esos segundos en compás y tempo con el mapa de tempo de la obra.
  - Por su propio puerto MIDI envía lo que Live entiende: Song Position Pointer, Continue, MIDI Clock (24 por negra) y Stop.
- **Ayudante** (`helper/dorico_ableton_bridge_helper.py`):
  - El plugin lo arranca en segundo plano con `uv` al cargarse, y el ayudante se cierra cuando se cierra Dorico. Solo corre una copia a la vez.
  - Al guardar, usa la Remote Control API de Dorico para lanzar *File → Export → Tempo Track* y pulsa OK.
  - Deja el mapa en `~/Library/Application Support/Dorico-Ableton Bridge/tempo.mid`, que el plugin recarga solo.
  - Prepara una copia para Live en `~/Music/Dorico-Ableton Bridge/`, con una nota larga, porque Live solo importa el tempo de un MIDI si una nota lo cubre.
- **Script de Live** (`ableton/DoricoAbletonBridge/`):
  - Live 11 no deja crear cambios de compás desde un script.
  - Por eso el script prepara la pista «Dorico-Ableton Bridge» en el compás 1, y el ayudante hace *Create → Import MIDI File* y contesta **Yes**.
  - Después el script comprueba el clip y lo borra. Los compases de Live quedan sustituidos por los de Dorico.

## Para desarrolladores

Tests del reloj y del mapa de tempo:

```bash
cmake --build build --config Debug --target DoricoAbletonBridgeTests
./build/DoricoAbletonBridgeTests_artefacts/Debug/DoricoAbletonBridgeTests
```

`DoricoAbletonBridgeHostCheck` carga el VST3 compilado y simula a Dorico en tiempo real. Úsalo con `DORICO_ABLETON_BRIDGE_PORT="Clock Test"` si Dorico ya tiene el plugin abierto. Si existe el archivo `~/Library/Logs/DoricoAbletonBridge.log`, el plugin escribe en él lo que recibe de Dorico.

## Licencia

[AGPL-3.0](LICENSE). Hecho con [JUCE](https://juce.com), que se usa bajo su opción AGPLv3.
