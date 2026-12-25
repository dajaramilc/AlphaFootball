<div align="center">

<img src="empaquetado/icono.png" alt="Logo de Alpha Football" width="110">

# Alpha Football

**Manager de fútbol de escritorio dibujado como un manga, con clubes de parodia.**
Dirige un club de 12 países día a día: arma el once, negocia fichajes, responde a la prensa,
cuida las finanzas y cumple (o no) lo que te pide la directiva.

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Pygame](https://img.shields.io/badge/Pygame-2.6-B30024)
![Versión](https://img.shields.io/badge/versión-0.6.0.3-000000)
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
| **Charla de vestuario** | **Tanda de penales** |
| <img src="docs/img/charla.png" alt="Charla de vestuario" width="400"> | <img src="docs/img/penales.png" alt="Tanda de penales" width="400"> |
| **Historias con decisiones** | **Ciudad deportiva** |
| <img src="docs/img/historias.png" alt="Capítulo de una historia" width="400"> | <img src="docs/img/ciudad.png" alt="Ciudad deportiva" width="400"> |
| **Retos** | **Crea tu club** |
| <img src="docs/img/retos.png" alt="Galería de retos" width="400"> | <img src="docs/img/crear_club.png" alt="Creación de un club" width="400"> |
| **Entrada de un clásico** | **Álbum del club** |
| <img src="docs/img/clasico.png" alt="Entrada de un clásico" width="400"> | <img src="docs/img/album.png" alt="Álbum del club por temporada" width="400"> |
| **Hub de la carrera** | **Plantilla** |
| <img src="docs/img/hub.png" alt="Hub" width="400"> | <img src="docs/img/plantilla.png" alt="Plantilla" width="400"> |
| **Copa Alpha** | **Cantera** |
| <img src="docs/img/copa_alpha.png" alt="Portada de la Copa Alpha" width="400"> | <img src="docs/img/cantera.png" alt="Cantera" width="400"> |
| **Campeones** | **Primer día en el club** |
| <img src="docs/img/campeones.png" alt="Celebración de un título" width="400"> | <img src="docs/img/primer_dia.png" alt="Llegada al club" width="400"> |
| **Finanzas** | **Objetivos de la directiva** |
| <img src="docs/img/finanzas.png" alt="Finanzas" width="400"> | <img src="docs/img/objetivos.png" alt="Objetivos" width="400"> |

Lo nuevo de cada versión está en [CHANGELOG.md](CHANGELOG.md).

## Características

**Formas de jugar**
- **Carrera** con un club de las 22 ligas o con el tuyo: historia, ciudad, escudo, uniforme, rivales, presupuesto, cantera y patrocinador. El club pobre empieza en la última división.
- **Retos**: catorce situaciones armadas (remontadas, tandas, un once con poca plata…) con tres medallas cada una, y un reto distinto cada día.
- **Copa Alpha**: crea tu propio torneo personalizado o juega una de las ocho plantillas listas.
- **Amistosos** entre dos clubes cualquiera.

**Mundo y calendario**
- 12 países y 22 ligas de 12 equipos. Inglaterra, España, Italia, Alemania, Francia, Brasil, Argentina, Colombia, Uruguay y Ecuador tienen 1ª y 2ª división, con ascensos y descensos; Arabia Saudita y Estados Unidos, solo 1ª.
- Una copa nacional por país, de eliminación directa y a partido único, desde La Taza de Té FA hasta la Copa Ladrones de Oro.
- Calendario con fechas reales: avanzas día a día (**CONTINUAR** hasta el próximo evento o **+1 DÍA**). Europa juega de agosto a mayo y Sudamérica por año calendario, cada continente con su propio cierre de temporada.
- Champions (36 clubes) y Libertadores (32) intercaladas con la liga: fase de grupos o de liga, eliminatorias de ida y vuelta y penales. El campeón vigente entra a la edición siguiente.
- Copa Intercontinental en diciembre entre el campeón de la Libertadores y el de Europa.
- Las otras ligas y copas se juegan en paralelo y se siguen desde OTRAS LIGAS.

**Partido y táctica**
- Simulación minuto a minuto con jugadas animadas y narración, velocidad x1/x2/x5, pausa con **P**, cambios y dirección en vivo. Cada gol se ve según cómo fue: cabezazo, chilena, panenka, vaselina, contragolpe y más, hasta 18 formas.
- 17 formaciones (puedes usar una para atacar y otra para defender) y 9 estilos de DT con ventajas entre estilos de ±6 %.
- Seis órdenes de equipo (línea, presión, ritmo, ancho, al robarla y entradas), papeles por jugador, marca al crack rival y balón parado. Una canchita animada muestra lo que ordenas y se guardan hasta tres planes.
- Tácticas por bandas: por dónde atacas, qué banda cargas atrás y en qué zonas presionas. El rival también lo hace, y el pospartido cuenta por dónde llegó cada uno.
- El DT rival cambia su plan durante el partido; tu segundo entrenador te lo cuenta, te aconseja y te pide sacar al que está fundido o con amarilla.
- 40 situaciones de partido con efecto real y animación propia, doce árbitros con carácter, clima y clubes enemigos.
- Charla de vestuario en los partidos importantes, antes de salir y al descanso: calmar, exigir o motivar. Cada jugador reacciona según su carácter.
- Tandas de penales jugables: eliges quién patea, a qué lado y a dónde se lanza tu portero.
- Más de 200 clásicos dentro de las ligas, con entrada propia, más faltas y más tarjetas. Un club puede tener varios.
- Si el partido es con lluvia, llueve también en las jugadas, los goles y los penales.
- Quince posiciones, con un puesto natural y hasta cuatro secundarios por jugador. El puesto exacto sale también en el mercado, las negociaciones y los filtros.
- Ficha completa y comparación de dos jugadores sin salir de la dirección de equipo.
- Forma en 5 niveles, moral, energía, lesiones, tarjetas y sanciones por competición.

**Entrenamiento**
- Tres intensidades, enfoque por línea y calendario semanal de entrenos y descansos. Entrenar duro la víspera deja las piernas pesadas.
- Hasta tres jugadores a la vez en cursos para aprender un puesto o un rasgo. También se adaptan a un puesto cercano jugando en él; un curso de posición dura entre 45 y 150 días según lo lejos que esté.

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
- Cantera con chicos que tienen historia, carácter y ánimo: planes, mentores, préstamos, liga y copa juvenil, captación y decisiones. Su potencial se ve como un rango que se va aclarando.
- Ciudad deportiva con diez instalaciones de cinco niveles, especialidades, encargados y sucesos. Cada obra cuesta plata y días, y mejora taquilla, entrenos, cantera, lesiones, energía, ánimo, ventas u ojeadores.

**Carrera del DT**
- Objetivos por secciones (liga, internacional, finanzas, marca, juveniles y ciudad deportiva) con premios, multas, advertencias y despido.
- Técnico con la cara que tú armes (peinado, barba, forma de la cara, gafas y ropa): sale en las noticias de tu club y en las ruedas de prensa.
- Tu club crece o se achica: cinco pilares (vitrina, hinchada, chequera, ciudad deportiva y cantera) y cinco escalones, De barrio a Gigante, que cambian presupuesto, marcas, exigencias y quién quiere venir. Los demás clubes también.
- Historial contra cada rival, con clásicos y enemigos.
- Calificación de DT que te sigue entre clubes y ofertas de otros banquillos; los clubes de la IA también cambian de técnico.
- Doce historias por capítulos con jugadores de tu plantel, 113 decisiones y 38 finales.
- Grandes momentos en escena, con 83 escenas a color y catorce celebraciones de campeón: tu primer día, títulos, ascensos, fichajes, debuts y despedidas, guardados para volver a verlos.
- Vestuario y moral, 61 eventos con decisiones y 60 logros.
- Álbum del club: leyendas, goleadores, títulos y quién creció más contigo, y cada temporada con su figura, su mejor once, cómo te fue y quién llegó o se fue.

**Noticias y prensa**
- Sección NOTICIAS y feed en el hub: fichajes (ganga, pago generoso, traición y récord de traspaso), liberaciones, rumores, títulos al instante, Balón de Oro, Sudamericano del Año, equipo del año y récords.
- Desde una noticia se abre la ficha del jugador y se le puede seguir en favoritos.
- Ruedas de prensa en las que hablas tú, uno de tus jugadores o los dos, con 8 tonos y preguntas según la situación real del partido (grupos, ida y vuelta, pelea por el título, descenso).
- Correo con acciones directas y resumen de fin de temporada.

**Aspecto y sonido**
- Todo el juego en manga: negro, blanco y rojo, con tres intros animadas que se turnan.
- Cada figura se parece al futbolista que parodia; el resto usa un set de caras genéricas. También tienen cara los 182 técnicos rivales. Los clubes tienen su color, su camiseta y un escudo reconocible.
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
| Dirección de equipo | **flechas** mover · **Espacio** cambiar · **[ ]** formación · **- =** estilo · **, .** mentalidad · **V** ficha · **X** comparar · **A** auto · **R** reservas · **T** tácticas · **P** órdenes |
| Historial de carrera | **R** rivales · **L** logros |
| Partido en vivo | **P** pausa · **V** velocidad · **T** táctica · **R** rival · **1-5** mentalidad · **6 7** consejos del segundo entrenador · **8** el cambio que pide · **Enter** saltar el gol o el aviso |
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
  charla.py, rivalidades.py, tanda.py   charla de vestuario, historial de rivales y penales
  club_propio.py, ciudad.py, historias.py, momentos.py   tu club, instalaciones, historias y escenas
  retos.py, torneo_libre.py   modo Retos y Copa Alpha
  carriles.py           ataque, defensa y presión por bandas
  aspecto.py, identidad.py   caras de jugadores y técnicos y colores de los clubes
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
