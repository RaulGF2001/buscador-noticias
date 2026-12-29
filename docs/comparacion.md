# Comparación de la búsqueda base y la mejorada

Generado por `indice/comparar.py` a partir de `indice/consultas.json` y `indice/juicios.json`. No editar a mano: volver a ejecutar el script.

- **Base:** `match` sobre `texto`.
- **Mejorada:** `titulo^3`, `subtitulo^2` y `texto`; mayoría de términos obligatoria (`2<75%`); bonificación por frase (`slop` 2); sinónimos al buscar.
- **Rel.:** documentos relevantes conocidos (limita el P@k máximo: con 1 relevante, P@5 no pasa de 0,2). **P@k:** proporción de relevantes entre los k primeros. **AP@10:** precisión media en los 10 primeros; sube si los relevantes salen antes. **X/H:** documentos de Xataka / Hipertextual entre los 5 primeros. **Total:** documentos que encajan.

| Consulta | | Rel. | P@5 base | P@10 base | AP@10 base | X/H base | Total base | P@5 mej. | P@10 mej. | AP@10 mej. | X/H mej. | Total mej. |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C1 | `MacBook Pro táctil` | 10 | 1.0 | 0.8 | 0.75 | 2/3 | 131 | 1.0 | 0.8 | 0.80 | 3/2 | 33 |
| C2 | `precio iPad mini OLED` | 3 | 0.6 | 0.3 | 1.00 | 3/2 | 256 | 0.6 | 0.3 | 0.92 | 2/3 | 19 |
| C3 | `cierre de BioWare` | 4 | 0.8 | 0.4 | 1.00 | 2/3 | 47 | 0.8 | 0.4 | 1.00 | 1/3 | 4 |
| C4 | `GTA 6` | 14 | 1.0 | 1.0 | 1.00 | 0/5 | 131 | 1.0 | 0.9 | 0.90 | 3/2 | 17 |
| C5 | `iPhone Duo` | 10 | 1.0 | 0.9 | 0.89 | 0/5 | 80 | 1.0 | 1.0 | 1.00 | 2/3 | 30 |
| C6 | `subida de precio Galaxy S26` | 1 | 0.2 | 0.1 | 1.00 | 3/2 | 268 | 0.2 | 0.1 | 1.00 | 3/2 | 10 |
| C7 | `instalar Windows 11 sin cuenta de Microsoft` | 1 | 0.2 | 0.1 | 1.00 | 0/5 | 488 | 0.2 | 0.1 | 1.00 | 0/5 | 41 |
| C8 | `coche eléctrico autonomía` (categoría: Movilidad y energía) | 14 | 0.8 | 0.7 | 0.59 | 5/0 | 95 | 1.0 | 0.8 | 0.73 | 5/0 | 44 |
| C9 | `¿Qué ha anunciado Apple para el hogar inteligente?` | 4 | 0.4 | 0.4 | 0.75 | 1/4 | 247 | 0.4 | 0.4 | 0.50 | 1/4 | 14 |
| C10 | `malware en Android` | 1 | 0.2 | 0.1 | 1.00 | 2/3 | 78 | 0.2 | 0.1 | 1.00 | 1/2 | 3 |
| **Media** | | | **0.62** | **0.48** | **0.90** | | | **0.64** | **0.49** | **0.88** | | |

## Los 5 primeros resultados de cada consulta

✓ relevante · ✗ no relevante

### C1. `MacBook Pro táctil`

*Necesidad:* Noticias sobre el MacBook Pro con pantalla táctil. Documentos relevantes conocidos: 10.

| # | Base | Mejorada |
|---|---|---|
| 1 | ✓ [Hipertextual] El MacBook Pro estrena pantalla táctil y OLED: Apple rompe su gran tabú | ✓ [Hipertextual] ¿Cuánto cuesta el MacBook Pro táctil más caro? Prepárate para llorar |
| 2 | ✓ [Hipertextual] ¿Cuánto cuesta el MacBook Pro táctil más caro? Prepárate para llorar | ✓ [Xataka] El nuevo MacBook Pro con pantalla táctil cuesta desde 3.349 euros en España: más de 1.000  |
| 3 | ✓ [Xataka] Apple se guardaba un 'One More Thing' para 2026, uno que llevamos 15 años esperando | ✓ [Xataka] He probado el nuevo MacBook Pro táctil: no tenía claro para qué querría tocar su pantalla. |
| 4 | ✓ [Hipertextual] Apple anuncia otro evento y todo apunta a un cambio histórico en el MacBook Pro | ✓ [Xataka] He visto al nuevo MacBook Pro táctil trabajar en un rodaje, un estudio de música y una ses |
| 5 | ✓ [Xataka] El nuevo MacBook Pro con pantalla táctil cuesta desde 3.349 euros en España: más de 1.000  | ✓ [Hipertextual] El MacBook Pro estrena pantalla táctil y OLED: Apple rompe su gran tabú |

### C2. `precio iPad mini OLED`

*Necesidad:* Precio del nuevo iPad mini con pantalla OLED. Documentos relevantes conocidos: 3.

| # | Base | Mejorada |
|---|---|---|
| 1 | ✓ [Hipertextual] ¡Por fin, Apple! El iPad mini OLED es oficial: más potente y delgado que nunca, pero tambi | ✓ [Hipertextual] ¿Cuánto pagarás por el nuevo iPad mini OLED en España y México? Todos sus precios |
| 2 | ✓ [Hipertextual] ¿Cuánto pagarás por el nuevo iPad mini OLED en España y México? Todos sus precios | ✓ [Hipertextual] ¡Por fin, Apple! El iPad mini OLED es oficial: más potente y delgado que nunca, pero tambi |
| 3 | ✓ [Xataka] El nuevo iPad Mini 2026 no sólo estrena panel OLED: también se planta con un A20 Pro para  | ✗ [Xataka] Apple prepara nueva ronda de lanzamientos con el MacBook táctil y el iPad Mini Oled de pro |
| 4 | ✗ [Xataka] Apple se guardaba un 'One More Thing' para 2026, uno que llevamos 15 años esperando | ✓ [Xataka] El nuevo iPad Mini 2026 no sólo estrena panel OLED: también se planta con un A20 Pro para  |
| 5 | ✗ [Xataka] Apple prepara nueva ronda de lanzamientos con el MacBook táctil y el iPad Mini Oled de pro | ✗ [Hipertextual] Apple anuncia otro evento y todo apunta a un cambio histórico en el MacBook Pro |

### C3. `cierre de BioWare`

*Necesidad:* El cierre del estudio BioWare por EA y sus consecuencias. Documentos relevantes conocidos: 4.

| # | Base | Mejorada |
|---|---|---|
| 1 | ✓ [Hipertextual] Adiós a 'Mass Effect': EA cierra BioWare y cancela el próximo juego de la saga | ✓ [Hipertextual] ¿Qué pasará con las IP de ‘Mass Effect’ y ‘Dragon Age’ tras el cierre de BioWare? |
| 2 | ✓ [Hipertextual] Esta petición con miles de firmas busca salvar 'Mass Effect' tras el cierre de BioWare | ✓ [Hipertextual] Esta petición con miles de firmas busca salvar 'Mass Effect' tras el cierre de BioWare |
| 3 | ✓ [Hipertextual] ¿Qué pasará con las IP de ‘Mass Effect’ y ‘Dragon Age’ tras el cierre de BioWare? | ✓ [Hipertextual] Adiós a 'Mass Effect': EA cierra BioWare y cancela el próximo juego de la saga |
| 4 | ✓ [Xataka] BioWare ayudó a definir el rol occidental y la inclusión en videojuegos, pero no cabe en l | ✓ [Xataka] BioWare ayudó a definir el rol occidental y la inclusión en videojuegos, pero no cabe en l |
| 5 | ✗ [Xataka] Ya sabemos lo que costará en el futuro jugar a una consola que no nos pertenece. Y no es a | — |

### C4. `GTA 6`

*Necesidad:* Artículos cuyo tema principal es el videojuego GTA 6. Documentos relevantes conocidos: 14.

| # | Base | Mejorada |
|---|---|---|
| 1 | ✓ [Hipertextual] Con 'GTA 6' a la vuelta de la esquina, Rockstar promete que 'GTA 7' no se tardará otros 8  | ✓ [Xataka] Hemos descubierto que en 'GTA VI' podremos utilizar la caca de perro como arma gracias a u |
| 2 | ✓ [Hipertextual] Hasta la caca de perro será un arma en 'GTA 6': revelada la última locura de Rockstar | ✓ [Hipertextual] 'GTA 6' llegaría a PC mucho antes de lo que todos pensábamos |
| 3 | ✓ [Hipertextual] 'GTA 6' lanza un nuevo tráiler de alto voltaje: acción y romance en Vice City | ✓ [Xataka] Por fin tenemos el tráiler de lanzamiento de 'GTA VI' y es tan espectacular como cabría es |
| 4 | ✓ [Hipertextual] Nueva filtración de 'GTA 6' deja a sus protagonistas al desnudo (literalmente) | ✓ [Hipertextual] Hasta la caca de perro será un arma en 'GTA 6': revelada la última locura de Rockstar |
| 5 | ✓ [Hipertextual] 'GTA 6' llegaría a PC mucho antes de lo que todos pensábamos | ✓ [Xataka] La última filtración de 'GTA VI' deja una decisión incómoda para los impacientes de PC: ju |

### C5. `iPhone Duo`

*Necesidad:* Artículos cuyo tema principal es el iPhone plegable iPhone Duo. Documentos relevantes conocidos: 10.

| # | Base | Mejorada |
|---|---|---|
| 1 | ✓ [Hipertextual] Mucho ojo con romper tu iPhone Duo: repararlo te saldrá más caro que comprar un iPhone nue | ✓ [Hipertextual] Apple restringe las reservas del iPhone Duo para combatir la reventa |
| 2 | ✓ [Hipertextual] Apple ya trabaja en el iPhone Duo 2 para resolver la mayor carencia del modelo original | ✓ [Hipertextual] Mucho ojo con romper tu iPhone Duo: repararlo te saldrá más caro que comprar un iPhone nue |
| 3 | ✓ [Hipertextual] Apple reconoce el problema del iPhone Duo y promete reemplazar los móviles afectados | ✓ [Xataka] iPhone Duo, análisis: el mayor cambio del iPhone en su historia no es el mejor iPhone. Es  |
| 4 | ✓ [Hipertextual] Buena suerte para comprar un iPhone Duo: las primeras unidades se agotan y las entregas ya | ✓ [Xataka] Apple responde a las pantallas rotas del iPhone Duo y, curiosamente, no es culpa de los us |
| 5 | ✓ [Hipertextual] Apple restringe las reservas del iPhone Duo para combatir la reventa | ✓ [Hipertextual] Apple reconoce el problema del iPhone Duo y promete reemplazar los móviles afectados |

### C6. `subida de precio Galaxy S26`

*Necesidad:* La subida de precio de los Samsung Galaxy S26. Documentos relevantes conocidos: 1.

| # | Base | Mejorada |
|---|---|---|
| 1 | ✓ [Hipertextual] Pésimas noticias si querías un Galaxy S26: Samsung sube sus precios desde hoy | ✓ [Hipertextual] Pésimas noticias si querías un Galaxy S26: Samsung sube sus precios desde hoy |
| 2 | ✗ [Xataka] Samsung Galaxy S26 FE, análisis: tener una pantalla 'Plus' por 200 euros menos tiene truco | ✗ [Xataka] Samsung Galaxy S26 FE, análisis: tener una pantalla 'Plus' por 200 euros menos tiene truco |
| 3 | ✗ [Hipertextual] Samsung pone el freno a la fabricación de móviles: “No hay beneficio, aunque vendamos” | ✗ [Hipertextual] Samsung pone el freno a la fabricación de móviles: “No hay beneficio, aunque vendamos” |
| 4 | ✗ [Xataka] De qué hablamos en 2026 cuando hablamos de un móvil premium: esto es lo que están haciendo | ✗ [Xataka] De qué hablamos en 2026 cuando hablamos de un móvil premium: esto es lo que están haciendo |
| 5 | ✗ [Xataka] Actualización a One UI 9 para los Samsung Galaxy: cuáles están ya actualizados y todos los | ✗ [Xataka] Mejores móviles: vota en los Premios Xataka Verisure 2026 |

### C7. `instalar Windows 11 sin cuenta de Microsoft`

*Necesidad:* Cómo instalar Windows 11 sin cuenta en línea de Microsoft, o el bloqueo de ese truco. Documentos relevantes conocidos: 1.

| # | Base | Mejorada |
|---|---|---|
| 1 | ✓ [Hipertextual] Microsoft bloquea el último truco para instalar Windows 11 sin una cuenta en línea | ✓ [Hipertextual] Microsoft bloquea el último truco para instalar Windows 11 sin una cuenta en línea |
| 2 | ✗ [Hipertextual] Este truco te permite instalar y actualizar Windows 11 2026 en ordenadores de hace 20 años | ✗ [Hipertextual] Este truco te permite instalar y actualizar Windows 11 2026 en ordenadores de hace 20 años |
| 3 | ✗ [Hipertextual] Microsoft prometió un Windows 11 con menos IA, pero la actualización 2026 añade más funcio | ✗ [Hipertextual] Microsoft recula con la IA en Windows 11 y retira 8 funciones de Copilot |
| 4 | ✗ [Hipertextual] Estas versiones de Windows 11 se quedan sin soporte desde hoy: cómo te afecta y qué puedes | ✗ [Hipertextual] Microsoft prometió un Windows 11 con menos IA, pero la actualización 2026 añade más funcio |
| 5 | ✗ [Hipertextual] Así funciona ViVeTool, la herramienta gratuita que permite activar funciones ocultas de Wi | ✗ [Hipertextual] La nueva búsqueda de Windows 11 cambia por completo la forma de usar tu PC |

### C8. `coche eléctrico autonomía`

*Necesidad:* Coches eléctricos o híbridos enchufables: modelos, compra, carga o autonomía. Documentos relevantes conocidos: 14.

| # | Base | Mejorada |
|---|---|---|
| 1 | ✓ [Xataka] Un estudio alemán le ha preguntado a los alemanes qué coche eléctrico recomendarían. Y la  | ✓ [Xataka] Un estudio alemán le ha preguntado a los alemanes qué coche eléctrico recomendarían. Y la  |
| 2 | ✓ [Xataka] El híbrido enchufable y eléctrico chino está arrasando el mercado. Algunos expertos apunta | ✓ [Xataka] Las ocho razones por las que el coche eléctrico se ha convertido en la compra más sensata  |
| 3 | ✓ [Xataka] Las ocho razones por las que el coche eléctrico se ha convertido en la compra más sensata  | ✓ [Xataka] Hay una carrera totalmente absurda por tener la carga más rápida del coche eléctrico. Geel |
| 4 | ✗ [Xataka] Con 100 kilómetros de autonomía y doble suspensión, un patinete quiere acabar con la idea  | ✓ [Xataka] Cargar el coche eléctrico sin garaje es el gran tema pendiente. Europa lo está resolviendo |
| 5 | ✓ [Xataka] El Type 01 es el nuevo Jaguar que no tiene ni una pizca de Jaguar (y eso es justo lo que n | ✓ [Xataka] La apuesta de Citroën por ganar el futuro de los coches eléctricos es la nostalgia. Hay mo |

### C9. `¿Qué ha anunciado Apple para el hogar inteligente?`

*Necesidad:* Productos que Apple ha anunciado para el hogar inteligente (evento 'Welcome home'). Documentos relevantes conocidos: 4.

| # | Base | Mejorada |
|---|---|---|
| 1 | ✓ [Hipertextual] Apple quiere llenar tu casa de cosas: nuevos Apple TV 4K, HomePod Mini 2 y Apple Home Coll | ✗ [Hipertextual] Apple y LG están por lanzar una oleada de dispositivos para el hogar inteligente |
| 2 | ✓ [Hipertextual] Apple presenta HomeView, su nueva apuesta para adueñarse del hogar inteligente | ✓ [Hipertextual] Apple presenta HomeView, su nueva apuesta para adueñarse del hogar inteligente |
| 3 | ✗ [Hipertextual] Apple y LG están por lanzar una oleada de dispositivos para el hogar inteligente | ✗ [Hipertextual] Apple anuncia su evento 'Welcome home': ¿Nuevos dispositivos para el hogar inteligente a l |
| 4 | ✗ [Xataka] Apple acaba de anunciar ‘Welcome Home’ para el 13 de octubre y todo apunta a estos disposi | ✓ [Hipertextual] Apple quiere llenar tu casa de cosas: nuevos Apple TV 4K, HomePod Mini 2 y Apple Home Coll |
| 5 | ✗ [Hipertextual] Apple anuncia su evento 'Welcome home': ¿Nuevos dispositivos para el hogar inteligente a l | ✗ [Xataka] Apple acaba de anunciar ‘Welcome Home’ para el 13 de octubre y todo apunta a estos disposi |

### C10. `malware en Android`

*Necesidad:* Malware o apps maliciosas que afectan a móviles Android. Documentos relevantes conocidos: 1.

| # | Base | Mejorada |
|---|---|---|
| 1 | ✓ [Hipertextual] Cuidado con los Android baratos de AliExpress: algunos llegan con malware casi imposible d | ✓ [Hipertextual] Cuidado con los Android baratos de AliExpress: algunos llegan con malware casi imposible d |
| 2 | ✗ [Xataka] Anthropic cree que algunos de sus modelos pequeños ya tienen la capacidad de propagarse si | ✗ [Xataka] Anthropic cree que algunos de sus modelos pequeños ya tienen la capacidad de propagarse si |
| 3 | ✗ [Hipertextual] Ojo con los emuladores de PS5 en GitHub: hay versiones falsas que roban tus contraseñas | ✗ [Hipertextual] Crear tu propia nube privada en casa con Umbrel: gratis, en tu viejo PC y con tienda de ap |
| 4 | ✗ [Hipertextual] Descubren un malware que te infecta con solo ver un anuncio | — |
| 5 | ✗ [Xataka] El CNI busca 17 perfiles técnicos para anticiparse a las amenazas de la IA y la cuántica:  | — |
