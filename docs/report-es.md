# Ayuda para el precio por noche en Madrid: informe del proyecto

[English](report-en.md) | **Español** | [Deutsch](report-de.md)

*Un resumen para el ámbito de negocio. Los detalles técnicos están en las diapositivas técnicas de la presentación y en los notebooks.*

## Resumen

- **El problema:** quien alquila un apartamento en Airbnb por primera vez no sabe qué precio cobrar. Un precio puesto por intuición suele ser demasiado alto (sin reservas) o demasiado bajo (dinero que se queda sin cobrar).
- **Lo que hemos construido:** una herramienta que sugiere un precio por noche, y un rango habitual, para un estudio pequeño o un apartamento de un dormitorio (hasta 2 huéspedes) en el centro de Madrid, a unos 20 minutos a pie de la Puerta del Sol.
- **Qué tal funciona:** con anuncios que nunca había visto, la sugerencia se equivoca en promedio unos **33 EUR por noche**. Suponer el precio típico del barrio se equivoca en 36 EUR. La herramienta es, por tanto, un **8 % más precisa**: una mejora real, pero modesta.
- **Cómo interpretarla:** como una zona razonable, no como un precio exacto. El rango habitual tiene unos 120 EUR de ancho.
- **Lo que no es:** no cubre otras ciudades ni distritos periféricos, y no garantiza reservas.

## El problema

Un anfitrión nuevo no conoce el mercado. Hay dos errores frecuentes:

| Error | Consecuencia |
|---|---|
| Precio demasiado alto | El calendario se queda vacío |
| Precio demasiado bajo | Hay reservas, pero se pierden ingresos |

Los anfitriones con experiencia aprenden a base de ensayo y error durante meses. Un anfitrión nuevo querría una referencia de mercado antes de publicar el anuncio.

## A quién ayuda y cómo

La herramienta es para **anfitriones nuevos** de apartamentos pequeños en el centro de Madrid. El anfitrión describe el apartamento (barrio, estudio o un dormitorio, camas, baños, noches mínimas y los servicios que ofrece) y recibe un precio sugerido y un rango.

Usos típicos:
- fijar el precio inicial de un anuncio nuevo;
- contrastar con el mercado un precio elegido por intuición;
- ver cómo se fijan los precios de los anuncios con lavavajillas o ascensor.

El objetivo de negocio es tener menos noches vacías y dejar menos dinero sin cobrar, decidiendo con datos en lugar de sensaciones.

## Qué hemos hecho

- **Datos:** anuncios públicos de Airbnb en Madrid (Inside Airbnb, CC BY 4.0; 23.109 anuncios, recogidos el 17 de septiembre de 2026) y la ubicación de las estaciones de metro de OpenStreetMap.
- **De quién aprende la herramienta:** 1.209 apartamentos pequeños cercanos al centro, con reservas en el último año y valorados con 4 estrellas o más por los huéspedes. Queremos que aprenda de precios que funcionan, no de anuncios vacíos o descuidados.
- **Lo que hemos dejado fuera a propósito:** las reseñas y el historial del anfitrión. Un anfitrión nuevo no tiene ninguno, así que una herramienta que dependiera de ellos no serviría para quien está pensada.
- **Cómo la hemos probado:** apartamos aproximadamente uno de cada cinco anuncios (242 anuncios) y no se lo mostramos a la herramienta mientras la construíamos. Todas las cifras de precisión de abajo salen de esos anuncios no vistos.
- **Equidad:** consideramos valorar los barrios según quién vive en ellos y decidimos **no** hacerlo. Sería un perfilado por origen y no es una medida válida de seguridad ni de calidad.

## Qué hemos encontrado en el mercado

Son patrones de anuncios pasados. Muestran asociación, no causa.

- El precio típico de estos apartamentos es de unos **163 EUR por noche**.
- **El barrio importa:** unos 151 EUR en Embajadores frente a unos 175 EUR en Cortes.
- Los **estudios** son más baratos que los apartamentos de un dormitorio (unos 154 EUR frente a 166 EUR).
- Los anuncios con **lavavajillas** o **ascensor** tienen precios unos 35 EUR y 22 EUR más altos. Probablemente señalan un edificio mejor o reformado, así que añadirlos no tiene por qué subir tu precio.
- **Los anuncios mejor valorados cobran más** (unos 142, 158 y 176 EUR del grupo de menor al de mayor valoración), y los más caros se reservan algo menos.

## Qué precisión tiene

| | Error medio por noche |
|---|---|
| Estimación ingenua (precio típico del barrio) | 36 EUR |
| Nuestra herramienta | 33 EUR |

- La mejora es de unos 3 EUR por noche. Es estadísticamente fiable, pero pequeña.
- El rango habitual tiene unos 120 EUR de ancho. Unos 8 de cada 10 anuncios cayeron dentro.
- La herramienta tiende a sobreestimar los anuncios baratos y a subestimar los caros, porque buena parte del precio depende de cosas que no ve: las fotos, los acabados, la calle exacta y el servicio del anfitrión.
- Varios enfoques de modelado rindieron casi igual. Elegimos uno probándolo solo con los datos de aprendizaje, antes de mirar los anuncios no vistos.

## La demo

La demo en Streamlit está disponible en español, inglés y alemán. Tres ejemplos de la herramienta real:

| Escenario | Resultado |
|---|---|
| Estudio en Embajadores, Wi-Fi y cocina | 148 EUR (rango 95 a 213 EUR) |
| Lo mismo, con lavavajillas y ascensor | 192 EUR (rango 140 a 257 EUR) |
| "En otra zona de Madrid" | Sin precio: "el modelo no cubre esta zona" |

La negativa del tercer caso es deliberada. La herramienta solo da un precio donde tiene evidencia.

## Valor de negocio y viabilidad

- **Coste:** lo ha construido una persona con datos abiertos y software de código abierto, sin coste de licencias. Funciona en un portátil. Ponerlo en línea es posible, pero no se ha probado.
- **Ilustración del valor:** cada 10 EUR de error de precio en unas 180 noches reservadas son unos 1.800 EUR al año. Es solo una ilustración. **No hemos medido cuánto se equivocan los anfitriones nuevos por su cuenta**, así que no podemos afirmar el ahorro real.
- **Privacidad y explicabilidad:** la herramienta usa solo características del anuncio, ningún dato personal, y puede mostrar qué factores pesan más.

## Límites y riesgos

- **Cobertura:** solo el centro de Madrid, a unos 1,3 km de la Puerta del Sol.
- **Datos:** unos 970 anuncios para aprender, una sola captura (septiembre de 2026) y precios cotizados, no precios realmente pagados.
- **Precisión:** modesta. La herramienta es una referencia de mercado, no una promesa.
- **Información ausente:** no se usan las fotos, el texto de las reseñas ni la calle exacta.
- **Precios cotizados:** algunos precios de los datos son cotizaciones para estancias de hasta dos semanas, que pueden llevar descuento.
- **Traducciones:** los textos en español y alemán deberían revisarlos hablantes nativos antes de usarlos en público.

## Próximos pasos

1. Ampliar a otras ciudades y distritos periféricos, con sus propios datos.
2. Actualizar los datos cada trimestre para que los precios sigan al mercado.
3. Añadir señales de calidad, como los acabados y el texto del anuncio; fotos solo con permiso de quien tenga los derechos.
4. Predecir con qué frecuencia se reservará un anuncio, además de su precio.
5. Medir cuánto se equivocan los anfitriones nuevos al estimar el precio por su cuenta, para cuantificar el beneficio real.

## Una línea de investigación

Más allá del producto, destaca una pregunta: **¿se puede hacer más fiable el rango habitual?** El rango ya sigue al precio predicho, algo más estrecho para los baratos y más ancho para los caros, pero la mejora es pequeña porque el modelo explica poco del precio. Un paso natural son intervalos ajustados por segmento (predicción conforme), y comprobar si sigue funcionando en meses posteriores y en otra ciudad, como Barcelona. Eso convertiría "funciona para el centro de Madrid en septiembre de 2026" en evidencia sobre hasta dónde se puede confiar en él. Es trabajo futuro; las fotos de los apartamentos podrían aportar la calidad que la herramienta hoy no ve, pero solo con el permiso de quien tenga los derechos.

## Dónde encontrar más

- `README-es.md`: cómo ejecutar el proyecto y la demo.
- `docs/`: una presentación (negocio y técnica) en tres idiomas.
- `notebooks/`: fuentes de datos, análisis exploratorio, y entrenamiento y evaluación, con todas las cifras de este informe.
