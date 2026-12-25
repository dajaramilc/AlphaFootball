<div align="center">

<img src="empaquetado/icono.png" alt="Logo de Alpha Football" width="110">

# Alpha Football

**Manager de fútbol de escritorio dibujado como un manga, con clubes de parodia.**
Dirige un club de 12 países día a día: arma el once, negocia fichajes, responde a la prensa,
cuida las finanzas y cumple (o no) lo que te pide la directiva.

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Pygame](https://img.shields.io/badge/Pygame-2.6-B30024)
![Versión](https://img.shields.io/badge/versión-0.6.0.2-000000)
![Plataforma](https://img.shields.io/badge/plataforma-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey)

<img src="docs/img/inicio.png" alt="Pantalla de inicio" width="820">

</div>

---

## Qué es

Alpha Football es un simulador de gestión futbolística hecho en **Python + Pygame**. Eres el DT:
eliges club en una de 22 ligas de 12 países, avanzas por un calendario con
fechas reales, juegas los partidos en vivo minuto a minuto y manejas todo lo que pasa fuera de la
cancha: mercado, contratos, vestuario, prensa, directiva y dinero. Los clubes y jugadores son
parodias (*Manchester Billete*, *Pool de Higado*, *FC Farcelona*, *Narconal*…).

## Capturas

| Partido en vivo | Dirección de equipo |
|---|---|
| <img src="docs/img/partido.png" alt="Partido en vivo" width="400"> | <img src="docs/img/direccion.png" alt="Dirección de equipo" width="400"> |
| **Hub de la carrera** | **Plantilla** |
| <img src="docs/img/hub.png" alt="Hub" width="400"> | <img src="docs/img/plantilla.png" alt="Plantilla" width="400"> |
| **Finanzas** | **Objetivos de la directiva** |
| <img src="docs/img/finanzas.png" alt="Finanzas" width="400"> | <img src="docs/img/objetivos.png" alt="Objetivos" width="400"> |

Lo nuevo de cada versión está en [CHANGELOG.md](CHANGELOG.md).

## Características

**Mundo y calendario**
- 12 países y 22 ligas de 12 equipos. Inglaterra, España, Italia, Alemania, Francia, Brasil, Argentina, Colombia, Uruguay y Ecuador tienen 1ª y 2ª división, con ascensos y descensos; Arabia Saudita y Estados Unidos, solo 1ª.
- Una copa nacional por país, de eliminación directa y a partido único, desde La Taza de Té FA hasta la Copa Ladrones de Oro.
- Calendario con fechas reales: avanzas día a día (**CONTINUAR** hasta el próximo evento o **+1 DÍA**). Europa juega de agosto a mayo y Sudamérica por año calendario, cada continente con su propio cierre de temporada.
- Champions (36 clubes) y Libertadores (32) intercaladas con la liga: fase de grupos o de liga, eliminatorias de ida y vuelta y penales. El campeón vigente entra a la edición siguiente.
- Copa Intercontinental en diciembre entre el campeón de la Libertadores y el de Europa.
- Las otras ligas y copas se juegan en paralelo y se siguen desde OTRAS LIGAS.

**Partido y táctica**
- Simulación minuto a minuto con jugadas animadas y narración, velocidad x1/x2/x5, cambios y dirección en vivo. Cada gol se ve según cómo fue: cabezazo, chilena, panenka, vaselina, contragolpe y más, hasta 18 formas.
- 17 formaciones (puedes usar una para atacar y otra para defender) y 9 estilos de DT con ventajas entre estilos de ±6 %.
- Seis órdenes de equipo (línea, presión, ritmo, ancho, al robarla y entradas), papeles por jugador, marca al crack rival y balón parado. Una canchita animada muestra lo que ordenas y se guardan hasta tres planes.
- El DT rival cambia su plan durante el partido; tu segundo entrenador te lo cuenta y te aconseja.
- 40 situaciones de partido con efecto real y animación propia, doce árbitros con carácter, clima y clubes enemigos.
- Charla de vestuario en los partidos importantes, antes de salir y al descanso, y tandas de penales jugables: quién patea, a qué lado y a dónde se lanza tu portero.
- Quince posiciones, con un puesto natural y hasta cuatro secundarios por jugador.
- Forma en 5 niveles, moral, energía, lesiones, tarjetas y sanciones por competición.

**Entrenamiento**
- Tres intensidades, enfoque por línea y calendario semanal de entrenos y descansos. Entrenar duro la víspera deja las piernas pesadas.
- Hasta tres jugadores a la vez en cursos para aprender un puesto o un rasgo. También se adaptan a un puesto cercano jugando en él.

**Mercado**
- Ventanas de fichajes por fechas; el último día de mercado se juega hora a hora.
- Negociación con contraofertas y respuestas en días, cláusulas, préstamos con el sueldo repartido, agentes libres reales y remates de clubes en quiebra.
- Liberar jugadores pagando su indemnización.
- La IA compra y vende con criterio: cuida su saldo, protege a sus figuras y no revende a quien acaba de llegar.
- El jugador también decide: una figura casi nunca acepta bajar de nivel, y puede decirte que no o pedir más sueldo.
- Precios según edad, posición y lesión; ojeador, favoritos e historial de pases.

**Club y dinero**
- Finanzas con taquilla, patrocinios (marcas de parodia), venta de camisetas, salarios, tope salarial y quiebra. Ningún club arranca una temporada con más de $350M.
- Historial de transacciones con la fecha de cada movimiento.
- Cantera con canteranos que suben al primer equipo.

**Carrera del DT**
- Objetivos por secciones (liga, internacional, finanzas, marca y juveniles) con premios, multas, advertencias y despido.
- Técnico con la cara que tú armes: sale en las noticias de tu club y en las ruedas de prensa.
- Historial contra cada rival, clásicos y enemigos con más tensión, y un álbum del club con el resumen de cada temporada.
- Calificación de DT que te sigue entre clubes y ofertas de otros banquillos; los clubes de la IA también cambian de técnico.
- Vestuario y moral, 61 eventos con decisiones y 31 logros.
- Álbum del club: goleadores, títulos y quién creció más contigo.

**Noticias y prensa**
- Sección NOTICIAS y feed en el hub: fichajes (ganga, pago generoso, traición y récord de traspaso), liberaciones, rumores, títulos al instante, Balón de Oro, Sudamericano del Año, equipo del año y récords.
- Desde una noticia se abre la ficha del jugador y se le puede seguir en favoritos.
- Ruedas de prensa con 8 tonos y preguntas según la situación real del partido (grupos, ida y vuelta, pelea por el título, descenso).
- Correo con acciones directas y resumen de fin de temporada.

**Aspecto y sonido**
- Todo el juego en manga: negro, blanco y rojo, con tres intros animadas que se turnan.
- Cada figura se parece al futbolista que parodia; el resto usa un set de caras genéricas. Los clubes tienen su color, su camiseta y un escudo reconocible.
- 281 marcas de parodia con logo.
- Efectos de sonido al moverse, elegir, entrar y volver. Se apagan en OPCIONES.

**Calidad de vida**
- Se juega entero con teclado, con control o con ratón ([guía](docs/navegacion.md)); la tecla **H** abre la ayuda de cada pantalla y **Ctrl+K** salta a cualquier pantalla, jugador o club.
- Lectura fácil: texto grande, colores para daltónicos y menos movimiento.
- 5 ranuras de guardado con guardado atómico, checksum y las tres últimas copias.
- Actualización automática: al abrir, el juego compara su versión con la de GitHub y se actualiza solo.
- Editor de clubes, colores, camisetas, jugadores, técnicos, ligas, copas y marcas, con deshacer y vuelta a la base original.
- Música propia, con aviso si no hay ninguna instalada.

## Instalación

### Juego ejecutable (sin instalar Python)

Descarga el ZIP de tu sistema en [Releases](https://github.com/dajaramilc/AlphaFootball/releases/latest), descomprímelo y
abre `AlphaFootball` (`AlphaFootball.exe` en Windows) con doble clic.

- **Linux:** ejecuta una vez `instalar_linux.sh` (viene en la carpeta) para verlo en el menú de
  aplicaciones; `instalar_linux.sh --quitar` lo saca.
- **Steam:** *Juegos → Añadir un juego que no es de Steam* y elige Alpha Football.
- **Tus datos** (partidas, preferencias, música y base editada) quedan fuera de la carpeta del juego:
  `~/.local/share/AlphaFootball` en Linux y `%LOCALAPPDATA%\AlphaFootball` en Windows. Si ya jugabas
  desde el código, copia ahí tu carpeta `saves/`.
- El ejecutable no se actualiza solo: avisa y descargas el ZIP nuevo.
- Para descargar música necesita `yt-dlp` y `ffmpeg` instalados en el sistema.

Para compilarlo tú en Linux: `pip install pygame-ce pyinstaller` y `empaquetado/construir.sh`.

### Desde el código

Requisitos: **Python 3.10+** y **pygame** (en `requirements.txt`). También sirve **pygame-ce**, que es la que
lleva el ejecutable y la que conviene si `pygame` no se instala en tu versión de Python. Usa solo una de las
dos: no pueden convivir.

```bash
git clone https://github.com/dajaramilc/AlphaFootball.git
cd AlphaFootball
pip install -r requirements.txt
python main.py
```

Las versiones nuevas llegan solas: al abrir el juego aparece el aviso de actualización.

Música: copia tus pistas (`.mp3`, `.wav`, `.ogg`, `.m4a`) en la carpeta `music/` o impórtalas
desde YouTube en OPCIONES (necesita `yt-dlp`, que el juego intenta instalar solo, y `ffmpeg`
en el PATH).

## Controles

| Dónde | Tecla |
|---|---|
| Cualquier pantalla | **flechas** mover · **Enter** elegir · **ESC** volver · **H** ayuda · **Ctrl+K** salto rápido · **+ −** volumen |
| Hub | **J** jugar · **D** +1 día · **N** noticias · **← →** pestañas · **R** resultados · **M** correo · **O** opciones |
| Dirección de equipo | **flechas** mover · **Espacio** cambiar · **[ ]** formación · **- =** estilo · **, .** mentalidad · **A** auto · **T** tácticas · **P** órdenes |
| Finanzas | **T** historial de transacciones |
| Ficha de un jugador ajeno | **F** agregar o quitar de favoritos |

La barra al pie de cada pantalla muestra sus atajos. Los botones del control están en [docs/navegacion.md](docs/navegacion.md).

## Estructura

```
main.py                 punto de entrada y máquina de estados de pantallas
VERSION                 versión instalada (la usa el actualizador)
alpha_football/
  engine.py             motor del partido
  calendario.py, dias.py, temporadas.py   calendario por fechas y temporadas por continente
  competiciones.py, intercontinental.py   copas internacionales
  directiva.py          objetivos, calificación de DT, despido
  finanzas.py           ingresos, gastos, camisetas, historial de transacciones, quiebra
  market.py, negociacion.py, prestamos.py, mercado_ia.py, dia_final.py   mercado
  noticias.py, noticias_gen.py, rumores.py   noticias
  prensa.py             ruedas de prensa
  logros.py, premios.py logros y premios individuales
  copas_nacionales.py   copa de cada país
  ordenes.py, posiciones.py, tacticas_guardadas.py   táctica fina
  incidentes_partido.py, ambiente.py   situaciones, árbitros y clima
  entrenamiento.py, voluntad.py, album.py   entrenos, decisión del jugador y álbum
  aspecto.py, identidad.py   caras de los jugadores y colores de los clubes
  sonidos.py, audio.py  efectos de los menús y música
  mando.py              control de juego
  forma.py, desarrollo.py, vestuario.py   rendimiento y progreso de los jugadores
  actualizador.py       actualización automática desde GitHub
  save.py               guardado por ranuras
  data/                 ligas, clubes, jugadores y marcas de parodia
  ui/                   una pantalla por archivo (hub, partido, noticias, finanzas…)
tests/                  tests por versión (scripts ejecutables)
empaquetado/            ejecutable e icono
herramientas/           generadores de intro, inicio, ligas y sonidos
docs/                   estilo de las pantallas, navegación e historial
docs/superpowers/       especificaciones y planes de los cambios grandes
```

## Tests

Cada archivo de `tests/` es un script que se ejecuta solo (usa una ventana *dummy*, no abre nada).
Córrelos **de a un archivo**; lanzar toda la carpeta en un solo proceso de pytest se cuelga.

```bash
python tests/test_objetivos_secciones.py
# todos, uno detrás de otro:
for f in tests/test_*.py; do python "$f" || echo "FAIL $f"; done
```

En Windows con consola cp1252, usa `PYTHONIOENCODING=utf-8` para evitar errores al imprimir.

## Créditos

Música de la intro: [Metal Song - Energetic](https://opengameart.org/content/metal-song-energetic), CC0 (dominio
público), de OpenGameArt. Detalle en `alpha_football/assets/intro/CREDITOS.txt`.
Los dibujos y los efectos de sonido son propios. Fuentes Teko y Archivo Narrow, con licencia OFL.

## Licencia

Uso personal / privado. No redistribuir sin autorización del autor.
