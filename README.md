# Landing page de eBird Argentina

Página del enlace de la bio de Instagram de [@ebird.arg](https://www.instagram.com/ebird.arg/).
Se publica con GitHub Pages desde la raíz de `main`: https://ebird-arg.github.io/landingpage/

En el encabezado: íconos a Instagram, Facebook, X, YouTube, el podcast en Spotify y la web de eBird Argentina
(se editan en `fuente/plantilla.html`, lista `.redes`).

Secciones (plegables, pensadas para celular). Una sección sin contenido no se muestra, y al entrar
se abre la primera visible (o la que pida el enlace, ej. `#aves`):

- **Links de las publicaciones**: los enlaces que se mencionan en los posts recientes. Se cargan a mano;
  si no hay ninguno vigente, la sección se oculta.
- **Noticias de eBird Argentina**: posts elegidos de https://ebird.org/region/AR/posts. Se cargan a mano.
- **#AveDeLaSemana**: directorio de las especies publicadas, agrupadas por familia en orden taxonómico de eBird,
  con buscador. Cada tarjeta lleva al post de Instagram y a las fichas de eBird y Birds of the World, con el crédito de la foto.

## Cómo actualizar

`index.html` se **genera**; no se edita a mano. Se editan los datos y se vuelve a generar:

```bash
python3 scripts/landing.py
```

Solo usa Python 3 (biblioteca estándar). La primera vez descarga la taxonomía de eBird en `.cache/`.

### Ave de la semana nueva

1. Guardar la foto cuadrada (480×480 JPG) como `assets/aves/<código eBird>.jpg` (ej. `suifly1.jpg`).
2. Agregar la especie y regenerar:

   ```bash
   python3 scripts/landing.py --agregar "Suiriri suiriri" \
     --url https://www.instagram.com/ebird.arg/p/XXXX/ --fecha 2026-12-04 \
     --credito "Autor ML123456 | Autor 2 ML654321"
   ```

### Links de las publicaciones

Una fila por link en `datos/enlaces.csv`:

| Columna | Uso |
|---|---|
| `fecha` | AAAA-MM-DD; ordena (más nuevo primero) |
| `etiqueta` | Opcional (ej. «Webinar») |
| `titulo`, `url` | Obligatorias |
| `descripcion` | Una o dos líneas |
| `boton` | Texto del llamado a la acción (por defecto «Abrir») |
| `publicacion` | Post de Instagram que menciona el link |
| `hasta` | Opcional: después de esa fecha el link se oculta solo |
| `imagen` | Opcional: ruta a una miniatura (ej. `assets/enlaces/webinar.jpg`) |

### Noticias

Una fila por post en `datos/noticias.csv`: `fecha` (AAAA-MM-DD, opcional), `titulo`, `resumen` (una o dos líneas),
`url` (el post en ebird.org) e `imagen` (opcional, 960×540, ej. `assets/noticias/equipo.jpg`).
Se muestran en el orden del archivo y la primera va en grande; abajo siempre hay un botón a todas las noticias.

## Estructura

```
index.html                  generado (lo que publica GitHub Pages)
assets/                     logo y fotos de las tarjetas (assets/aves/<código>.jpg)
datos/                      aves-de-la-semana.csv, enlaces.csv y noticias.csv
fuente/plantilla.html       HTML, CSS y JS de la página
scripts/landing.py          generador
```

Fotos: Macaulay Library, con crédito a cada autor/a en la tarjeta.
