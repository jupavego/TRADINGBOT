# T187–T189 · La nulidad de la medida con la que el vigía da sus veredictos

**Fecha:** 2026-12-11, desde la portátil. **Modo: SIMULADO.** Solo análisis: no se tocó el
pre-registro (`t187_asimetria_v1`, huella `0d4977fa…`), ni sus reglas, ni sus umbrales, ni sus fechas.
De la ventana que se mide (desde el 19-nov) solo se leyeron conteos —cuántas operaciones y cuántos
días—; ninguna diferencia ni su signo.

## 1. La respuesta corta

**No pasa.** Con reglas que no cambian nada, la que más falla (T189 a 1 h) da PASA el **7,8 %** de
las veces (78 de 1 000; admisibles, 37) frente al **2,5 %** prometido: unas **tres veces más**. En el
15 % de los pre-registros sin efecto el vigía adoptaría solo al menos una regla (1 de cada 7).

Según T216, un PASA de T187–T189 no decide por sí solo. **◆ resuelta el 2026-12-11** (el usuario
delegó: «toma tú la mejor decisión»): **el vigía solo avisa** (§5). Para que valga en la primera
mirada tiene que estar en `main` antes del 2026-12-17 00:00 UTC (16-dic, 19:00 en Colombia).

## 2. Qué se midió

La medida es `day_block_ci` (`eim/paper/asym/verdict.py`): el IC al 98,33 % por bloques de día. Se
juzga **como se usa**, con las funciones reales (`judge_book`, `judge_maker`): tres miradas a 28, 56
y 84 días sobre pares que se acumulan, mínimos del pre-registro, la caída de costo y las dos mitades
de T189, y el primer veredicto que no es EN CURSO como definitivo. Un falso positivo es un PASA de
una regla que, por construcción, no cambia nada en media.

| Nivel | De dónde sale |
|---|---|
| **2,5 % por regla** | α = 0,05 repartido en tres miradas con un IC de dos colas; solo la de arriba es PASA |
| **12,5 % para «alguna de las cinco»** | 5 × 2,5 %: el pre-registro no corrige entre reglas |

Tamaños (portátil, 22 días de ventana): ≈ 30 operaciones de perfil al día, 1 de cada 5 repetida
(T187b) y 1 de cada 5 con peso > 1 (T187c); 50, 20 y 7 ideas emparejadas al día en 15 m, 1 h y 4 h.
En la primera mirada: ≈ 850 operaciones y ≈ 1 395 / 566 / 204 ideas. T187b y T187c leen el libro
central (T196), así que los dos equipos deciden casi con los mismos datos.

## 3. Resultado

Cuántas veces PASA una regla sin ningún efecto, sumando las tres miradas:

| Regla | Se adopta sola | Sintético (3 000) | Real de antes del 19-nov (1 000) | Frente a 2,5 % |
|---|:--:|--:|--:|---|
| T187b · una idea, un riesgo | sí | 2,9 % | 1,1 % | pasa |
| T187c · el peso no sube por rasguños | sí | 3,9 % | 5,5 % | **no pasa**, por poco |
| T189 · límite a 15 m | sí | 3,8 % | 4,0 % | **no pasa**, por poco |
| T189 · límite a 1 h | sí | **7,4 %** | **7,6 %** | **no pasa: el triple** |
| T189 · límite a 4 h | sí | 0 % | 0 % | no puede pasar (§5) |
| T188 · la mitad sigue corriendo | no: ◆ | 15,6 % | 2,0 % (§6) | no pasa en el sintético; informativa |
| **Alguna de las cinco** | | **15,4 %** | — | admite 12,5 %: **algo por encima** |

Tolerancia de T216 (percentil 99 de la binomial): hasta 3,2 % por regla y 13,9 % para «alguna» con
3 000 repeticiones; hasta 3,7 % con 1 000. Las 3 000 son dos corridas independientes (1 000 con la
semilla del registro, la publicada, y 2 000 con otra).

**El 17-dic es la mirada que más pesa:** solo en ella, T189 a 1 h da PASA en falso el 4,6 % de las
veces (le tocaría el 0,83 %) y alguna de las cinco, el 9 %.

## 4. Por qué

En T189 a 1 h se juntan dos cosas, cada una con cerca de la mitad del exceso:

1. **Los días se parecen.** El ahorro de una orden límite se mide sobre el riesgo de la idea, que es
   menor los fines de semana y en las rachas de poca volatilidad. El IC remuestrea días **sueltos**
   y no ve las rachas: sale demasiado estrecho. Con los días barajados los falsos PASA bajan del
   8,5 % al 4,3 %. Con datos reales, igual: 7,6 % por semanas enteras y 2,8 % por días sueltos.
2. **Pocas ideas mandan.** Las que acaban distinto con límite que a mercado son unas cuatro velas al
   mes. Un tramo en que no cae ninguna mala parece ahorro sin precio.

En T187c manda lo segundo: recortar el peso parece gratis hasta que llega una ganadora grande.

## 5. La decisión: solo avisar, y por qué

1. **T189 encendería sola algo que ya se cerró sin adoptar.** La entrada límite en 1 h y 4 h iba en
   el paquete de T143, que terminó el 2026-11-28 como «medida, no se adopta»: −0,082 R por operación
   frente a −0,033 R de la mesa principal, y sin diferencia en las operaciones comunes
   (`v2/reports/t143_cierre.md`). Si T189 PASARA, volvería a la mesa principal sin preguntar.
2. **Lo adoptado no se retira solo.** La adopción es de un solo sentido (BACKLOG T187–T189 (2)).
3. **En 4 h T189 no puede pasar:** el ahorro de costo antes del 19-nov es de 0,019 R y el
   pre-registro pide 0,04 R. En 1 h está justo en el borde (0,039 R).
4. **El freno ya estaba previsto.** El pre-registro contempla `EIM_ASYM_ADOPT=0`: mide y da
   veredicto sin adoptar, y no cambia reglas, umbrales ni fechas.

**Qué cambia en el código:**
- `EIM_ASYM_ADOPT` pasa a valer `0` por defecto (`eim/api/config.py`): así llega a los dos equipos
  con el despliegue automático. Un equipo que lo tuviera puesto a `1` seguiría adoptando.
- La revisión de cada hora (`GET /v2/paper/asymmetry`) dice en `por_decidir` qué reglas PASAN y
  esperan al usuario.
- **Se cierra una trampa:** la adopción se fechaba en el veredicto, así que encenderla semanas
  después habría cambiado los libros hacia atrás, en contra del pre-registro. Ahora vale desde el
  00:00 UTC siguiente a encenderla.

**Qué falta:** el informe de cada mirada que prepara T202 pregunta por T188 y por lo ya adoptado,
pero no por una regla automática que PASE sin adoptarse. Son un par de líneas en `asym_look`
(`eim/operation/closings_build.py`, rama `claude/t202-cierres-fecha`, sin fusionar).

**Lo que se deja pasar.** El exceso es moderado —salvo T189 a 1 h—, todo es simulado y una regla
buena que pase esperará una respuesta en vez de entrar al día siguiente. Es poco frente a cambiar la
mesa principal, sin marcha atrás, con una medida que se sabe que se equivoca más de lo que promete.

## 6. Límites

- El caso del registro es **sintético**, con la forma de lo anterior al 19-nov. Lo contrasta
  `scripts/t187_nulidad_real.py` con 529 operaciones del libro (29 días) y con las ideas reales de
  15 m, 1 h y 4 h (64, 1 408 y 245 días), todas de antes de esa fecha.
- El peso de las operaciones de T187c es supuesto en las dos versiones: antes del 19-nov casi
  ninguna pasaba de 1, así que se reparte al azar con la proporción de la ventana.
- T188 también se mide, pero no cuenta para el veredicto: no se adopta sola. Su 15,6 % supone que los
  días se parecen tanto como en los 29 medidos; con días sueltos baja al 2 % (prueba suelta, que el
  script no guarda). Si llega a PASAR, ese parecido es lo primero que hay que mirar.
- Que la nulidad no pase **no** dice que una regla sea mala: dice que un PASA, por sí solo, no basta.
  Un NO PASA tampoco cambia.

## 7. Dónde está

`v2/eim/analytics/nulls/cases_asym.py` (el caso), `registry.py` (`t187_veredicto`),
`v2/tests/analytics/test_t187_nulidad.py`, `v2/scripts/t187_nulidad_real.py` →
`v2/reports/t187_nulidad/nulidad_real.json`, sello en `v2/reports/nulls/nulidad_2026-12-11.md` y
`v2/docs/MEDIDAS.md`.
