# TECNO.BUILD · Skills y procesos

El lugar donde vive cómo trabajamos en TECNO.BUILD. Cada proceso está escrito como una **skill de Claude Code**: así todo el equipo trabaja con el mismo estándar, y cuando alguien aprende algo nuevo, lo suma acá y le llega a todos.

> **Repo privado.** Tiene datos internos (proveedores, códigos, criterios). No se comparte fuera del equipo.

## Qué hay

| Plugin | Qué hace | Estado |
|---|---|---|
| `tecnobuild-base` | Qué es la empresa, qué se puede afirmar y qué no, voz, marca y códigos TB. Lo usan todas las demás. | ✅ v0.1.2 |
| `cotizaciones` | Pedido de cotización a la fábrica (cliente → proveedor); costo landeado de la importación; plantilla, cotización de fábrica → Excel → PDF para el cliente | ✅ v2.3.0 |
| `catalogos` | Catálogo de proveedor → catálogo TECNO.BUILD (PDF + Figma) y maestro de modelos | ✅ v1.0.0 |
| `aportar` | Sumar lo que aprendiste al repo sin saber git | 🔜 |

## Instalar (una sola vez)

Necesitás Claude Code y una cuenta de GitHub invitada a este repo (pedile a Olivier que te invite).

En Claude Code, escribí:

```
/plugin marketplace add osaintnom/tecnobuild-skills
```

```
/plugin install tecnobuild-base@tecnobuild
```

```
/plugin install cotizaciones@tecnobuild
```

```
/plugin install catalogos@tecnobuild
```

Probá que quedó bien: en una conversación nueva preguntá *"¿qué no podemos prometerle a un cliente de TECNO.BUILD?"*. Tiene que responder con la lista de la empresa (garantías, plazos, equipo propio…).

## Actualizar

Cuando alguien suma algo y se aprueba, actualizás con:

```
/plugin marketplace update tecnobuild
```

## Sumar lo que sabés

Ver [CONTRIBUIR.md](CONTRIBUIR.md). Resumen: le pedís a Claude que lo sume, Claude prepara la propuesta y alguien del equipo la revisa antes de que le llegue a todos.

## Cómo está ordenado

```
.claude-plugin/marketplace.json   índice de plugins (lo lee Claude Code)
plugins/<plugin>/skills/<skill>/  cada skill: SKILL.md + references/ + assets/ + scripts/
procesos/                         instructivos para leer como persona
plantillas/nueva-skill/           punto de partida para una skill nueva
CHANGELOG.md                      qué cambió y cuándo
```
