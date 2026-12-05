# Preguntas que pueden hacerte, con respuestas cortas

[English](qa-en.md) | **Español** | [Deutsch](qa-de.md)

Notas de estudio para la presentación. Todas las cifras salen de los archivos del proyecto (`models/`, `MODEL_CARD.md`, los notebooks). Responde con tus palabras; la parte en negrita es la frase que hay que recordar.

## Cifras que debes saber de memoria

| Qué | Valor |
|---|---|
| Anuncios de Madrid (sin filtrar) | 23.109 |
| Anuncios usados | 1.209 (967 entrenamiento, 242 test) |
| Variables | 19 |
| Modelos comparados | 6 supervisados + referencia, más KMeans |
| Modelo final | LightGBM |
| Error en test (MAE) | 33,2 EUR (IC 95 % 30,0-36,8) |
| Error de la referencia | 36,2 EUR (IC 95 % 32,8-40,1) |
| Mejora | 3,0 EUR, 8,4 %, Wilcoxon p = 0,008 |
| R2 | aproximadamente 0,13 |
| Rango del 80 % | 118 EUR de ancho de media (110 a 126 EUR según el precio predicho); cubre el 85 % de los anuncios de test |
| Demo | estudio en Embajadores 148 EUR (95-213); con lavavajillas y ascensor 192 EUR (140-257) |

## Sobre el problema y los datos

**1. ¿Por qué es útil este problema?**
**Un anfitrión nuevo no conoce el mercado, y un precio equivocado cuesta reservas (si es alto) o ingresos (si es bajo).** La herramienta le da una referencia antes de publicar.

**2. ¿De dónde salen los datos y puedes usarlos?**
De Inside Airbnb, Madrid, captura fechada el 17 de septiembre de 2026, licencia CC BY 4.0. Cito la fuente y no republico los datos, así que `data/` no está en el repositorio y el README explica cómo descargarlos.

**3. ¿Por qué solo 1.209 de 23.109 anuncios?**
**Me quedé solo con la población para la que sirve la herramienta:** viviendas enteras para hasta 2 huéspedes y como máximo 1 dormitorio, activas (una reseña en el último año), con valoración de 4 estrellas o más, a menos de 1,3 km de la Puerta del Sol y con un precio cotizado de hasta 14 noches.

**4. ¿Filtrar por valoración y actividad introduce un sesgo?**
Sí, y es deliberado: **quiero que la herramienta aprenda de precios que funcionan, no de anuncios vacíos o descuidados.** El límite es que dice lo que cobran anuncios activos y bien valorados, no lo que podría cobrar uno malo. Las reseñas eligen las filas; nunca son variables del modelo.

**5. ¿Por qué limitaste las cotizaciones a 14 noches?**
Un precio es la cotización de una estancia concreta. Las estancias largas suelen llevar descuento, así que mantuve cotizaciones de hasta 14 noches. El precio cotizado no es el precio realmente pagado; es un límite que declaro.

**6. ¿Comprobaste que no hay fuga de información?**
Sí. **Se excluyen las reseñas, el historial del anfitrión y las columnas de cotización del precio.** La imputación, el escalado y la codificación ocurren dentro de cada pliegue de validación cruzada, y el test se usó una sola vez, al final.

## Sobre el método

**7. ¿Por qué regresión y por qué MAE?**
El objetivo es un precio en euros, por eso regresión. **El MAE está en euros por noche, que un anfitrión entiende directamente.** RMSE y R2 se dan como métricas secundarias.

**8. ¿Qué modelos probaste y por qué esos?**
Ridge y KNN (simples, lineal y por distancia), Random Forest y Gradient Boosting (árboles), XGBoost y LightGBM (boosting moderno), más una referencia (mediana del barrio). Seis modelos supervisados, más del mínimo de cinco. Todos usan Pipeline y GridSearchCV con 5 pliegues.

**9. ¿Por qué LightGBM, si XGBoost fue mejor en el test?**
**Elegí LightGBM por validación cruzada antes de abrir el test.** Quedarme con el ganador del test después sería elegir a conveniencia. Los seis modelos no se distinguen con claridad (los intervalos de CV se solapan), así que la elección apenas cambia el resultado práctico.

**10. ¿Cómo sabes que no hay sobreajuste?**
Validación cruzada dentro de un Pipeline, búsqueda de hiperparámetros solo con los datos de entrenamiento y un test (242 anuncios) usado una vez. El error en test (33,2) está en el mismo rango que el de CV (37,1; con solo 242 anuncios de test esa estimación es ruidosa), y el modelo supera a la referencia en ambos.

**11. ¿Qué aportó KMeans?**
Es la parte no supervisada. **k = 2 con una silueta de 0,19, es decir, segmentos débiles.** Lo cuento con honestidad: el mercado no se separa en grupos claros.

**12. ¿Probaste deep learning?**
No. Con unos 970 registros y variables tabulares, los modelos lineales y de árboles son la opción habitual, y no cabe esperar que una red neuronal ayude.

## Sobre los resultados

**13. La mejora es de solo 3 EUR. ¿Merece la pena?**
La mejora es modesta. **El modelo da una referencia de mercado y un rango habitual; no da precisión al euro.** La cifra de retorno es solo una ilustración (10 EUR de error de precio en unas 180 noches son unos 1.800 EUR al año); no he medido cuánto se equivocan por su cuenta los anfitriones nuevos.

**14. ¿La mejora de 3 EUR es real o ruido?**
**Una prueba de Wilcoxon pareada da p = 0,008.** Los dos intervalos del 95 % se solapan, pero la prueba pareada compara ambos modelos sobre los mismos anuncios, que es la comparación correcta.

**15. ¿Por qué R2 es solo 0,13?**
Gran parte del precio depende de cosas que la herramienta no ve: fotos, acabados, la calle exacta y el servicio del anfitrión. La señal en los datos es débil (todas las correlaciones con el precio son menores de 0,25), así que juzgo el modelo frente a una referencia, no frente a una puntuación perfecta.

**16. ¿Qué significa el rango de precio?**
Es el percentil 10 al 90 de los errores fuera de muestra en los datos de entrenamiento, escalado por una recta que crece con el precio predicho. **Apunta a 8 de cada 10 anuncios y cubrió el 85 % de los de test (intervalo del 95 %: 80 a 89 %).** El ancho sigue al precio predicho, de unos 110 EUR en el tercio más bajo a 126 EUR en el más alto, pero solo un poco, porque el error crece solo débilmente con el precio. Es una zona razonable, no un precio exacto.

**17. ¿Dónde lo hace peor el modelo?**
Sobreestima los anuncios baratos y subestima los caros (Spearman 0,85 entre el error y el precio real), un efecto típico cuando la señal es débil. El error es mayor en el tercio más alto de precios predichos (37,3 frente a 31,2 EUR). La cobertura del rango también es menor ahí (83 % frente a 88 %), pero los intervalos del 95 % se solapan (73 a 89 % y 79 a 93 %), así que esa diferencia no está establecida. Por grupos, los estudios se sobreestiman en unos 11 EUR de media.

**18. ¿Un lavavajillas y un ascensor suben el precio?**
**No, es una asociación, no una causa.** Probablemente señalan un edificio mejor o reformado. Añadir uno no tiene por qué subir tu precio, y la demo lo avisa.

**19. ¿El resultado se mantiene si cambias la selección?**
**La conclusión se mantiene, pero cambia el mejor modelo.** Con un filtro más estricto (valoración de 4,5 o más, 1.032 anuncios) todos los modelos siguen superando a la referencia en validación cruzada (39,9 EUR), pero el mejor modelo pasa a ser el random forest (35,9 EUR), otra señal de que los modelos no se distinguen con claridad. En el test de esa tabla, KNN queda a la par de la referencia (36,4 frente a 36,3 EUR).

## Sobre la demo, el alcance y la ética

**20. ¿Por qué la demo se niega a dar precio en "En otra zona de Madrid"?**
**Porque la herramienta solo da un precio donde tiene evidencia.** Cubre seis barrios del centro; fuera de ellos estaría adivinando.

**21. ¿Por qué no usas coordenadas, reseñas ni fotos?**
Un anfitrión nuevo no tiene reseñas, y la demo solo conoce el barrio, no la dirección exacta. No uso fotos porque no las descargué: pertenecen a los anfitriones y las condiciones de Airbnb no permiten el acceso automatizado. Las fotos son un posible paso futuro, solo con permiso. Sustituir las coordenadas exactas, las distancias y la densidad por la ubicación a nivel de barrio subió el error de validación cruzada del random forest solo unos 0,3 EUR (de 36,07 a 36,38; ruido de unos 2,2 EUR).

**22. ¿Hay riesgo ético o de equidad?**
Decidí no valorar los barrios según quién vive en ellos: sería perfilar por origen y no es una medida válida de seguridad ni de calidad. El modelo usa solo características del anuncio, sin datos personales. La ficha del modelo enumera los usos fuera de alcance, como fijar precios automáticamente sin que una persona lo revise.

**23. ¿Se puede desplegar?**
Funciona como app de Streamlit en un portátil, sin coste de licencias. El alojamiento en línea es posible, pero no lo he probado. En producción actualizaría los datos cada trimestre para que los precios sigan al mercado.

## Sobre el futuro

**24. ¿Qué harías con más tiempo?**
Ampliar a otras ciudades y distritos periféricos, actualizar los datos cada trimestre, añadir señales de calidad (acabados, texto del anuncio; fotos con permiso), predecir la ocupación además del precio y hacer que el rango se adapte al nivel de precio. También medir cuánto se equivocan los anfitriones nuevos por su cuenta, para cuantificar el beneficio real.

**25. ¿Cuál es la mayor limitación?**
**Precisión modesta, con un conjunto de datos pequeño, de una sola captura, con precios cotizados y solo para el centro de Madrid.** Es una referencia para un anfitrión nuevo, no una garantía.

## Sobre la generalización

**26. ¿Funciona el modelo en un barrio que no ha visto?**
**En parte.** Dejé fuera un barrio cada vez y lo predije con un modelo entrenado con los demás. El error subió unos 2,4 EUR respecto a una división aleatoria (39,2 frente a 36,7 EUR), así que parte de la capacidad del modelo es específica de los barrios que ha visto. Aun así superó a una referencia que ignora la ubicación en 1,1 EUR (intervalo del 95 %: 0,2 a 2,3 EUR, remuestreando barrios), y Ridge rindió casi igual que LightGBM. Los seis barrios están en el centro, así que esto no dice nada de los distritos periféricos ni de otras ciudades.

**27. ¿Se mantiene el modelo a lo largo del tiempo?**
**No entre capturas.** Lo probé con una captura anterior (junio de 2026). El nivel de precios se movió unos 30 EUR en tres meses, así que un modelo ajustado con una captura se equivocaba aproximadamente en esa cantidad en la otra: el error fue de 42 a 50 EUR, frente a 32 a 37 EUR dentro de una captura. Conservó algo de capacidad para ordenar, pero no tuvo una ventaja constante sobre la mediana del barrio a lo largo del tiempo, y el rango habitual cubrió del 57 al 73 % en lugar del 80 %. Hay que actualizar los datos para cada captura o temporada. Reescalar los precios con un índice de mercado de cada captura (la mediana de los precios cotizados de todas las viviendas enteras pequeñas del archivo) elimina la mayor parte del desplazamiento de nivel: el error medio baja a como mucho 3 EUR y el error a 36 a 40 EUR. Pero entonces el modelo no mejora la mediana del barrio en los anuncios de junio y solo mejora 1,0 EUR en los anuncios nuevos de septiembre (no significativo). Solo se pudo usar una captura anterior (el archivo de diciembre de 2025 no tiene precios), así que no se ha hecho una comparación año contra año.

**28. ¿Mejorarían el modelo más datos o modelar el nivel de precios?**
**Solo un poco.** Lo probé. Añadir las capturas anteriores (marzo y junio) al entrenamiento no ayudó con claridad (32,7 a 33,2 EUR frente a 33,2 EUR), porque la mayoría de los anuncios aparece en todas las capturas, así que hay pocos pisos nuevos. Las variables de distancia y densidad tampoco ayudaron. La curva de aprendizaje sigue bajando despacio, así que más anuncios distintos ayudarían un poco. Modelar el nivel de precios (predecir el precio relativo a un índice de mercado de la captura) eliminó el sesgo entre capturas: el error medio bajó de hasta 34 EUR a como mucho 5 EUR, y el rango cubrió más anuncios en seis de siete casos. Pero frente a una referencia que también conoce el nivel de precios, la ventaja del modelo en anuncios totalmente nuevos es de solo 0,4 a 1,2 EUR (1 a 3 %) y no es estadísticamente significativa. Son resultados exploratorios; el modelo publicado no cambia.
