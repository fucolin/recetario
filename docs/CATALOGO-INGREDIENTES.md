# Catálogo de ingredientes y referencias

## Identidad

Cada producto tiene un ID de la forma `cm-ing-000001`, único, inmutable y no reutilizable. Cambiar un nombre o categoría no cambia el ID. El registro compartido contiene ID y nombre; las clasificaciones y estados de uso de aplicaciones consumidoras son independientes. Mantener la secuencia de altas y comprobar la identidad antes de crear un producto. Conservar correspondencias cuando se retire un duplicado.

## Vincular ingredientes al crear una receta

Antes de consultar productos, reconoce el agua de preparación. Agua, agua fría, caliente, templada o hirviendo y agua de cocción de la pasta comparten **Agua** (`cm-ing-000002`). Conserva el nombre culinario, las cantidades y las notas. Nunca propongas crear una ficha ni confirmar una genérica para estas aguas. El guardado completa la referencia en el maestro y el JSON. La referencia histórica `cm-ing-000003` se admite al leer fichas anteriores de agua de cocción y se normaliza al volver a guardarlas.

En «agua o caldo de pollo» aplica la regla solo a la rama del agua. Mantén la elección pendiente. No extiendas la regla por coincidencia parcial a agua mineral, agua con gas u otros productos.

Casa Marisa asigna la identidad de las fichas nuevas. Al preparar una receta, consulta el catálogo en ese momento con `consultar_catalogo_productos` en la conexión de Casa Marisa. Una ficha recién creada aparece en la siguiente consulta. En el catálogo autenticado también se puede descargar una copia actual para trabajar con las herramientas del recetario.

1. Busca por el nombre completo del ingrediente. Si la receta pide «guisantes congelados», elige esa ficha. Si falta o hay varias coincidencias, resuelve la elección antes de guardar. Las variaciones culinarias, como «boniato pelado», pueden compartir ficha cuando el nombre o los alias lo respaldan.
   Si solo hay ficha genérica, pregunta en el chat «¿Quieres vincular “guisantes congelados” a “Guisantes” o crear “Guisantes congelados” en el catálogo?» y espera la respuesta. Si acepta la genérica, conserva el nombre culinario y anota en esa línea `generico_confirmado: {ingrediente: guisantes congelados, id: cm-ing-000095}` con el nombre e ID reales. Si elige crear, da de alta el producto en el catálogo privado con el formulario autenticado de Casa Marisa, vuelve a consultarlo y guarda el ID devuelto.
2. Guarda el ID en `catalogo_ref` dentro del YAML de la receta. Usa ese mismo ID en los ingredientes básicos y en las alternativas cuando corresponda.
3. Ejecuta `python tools/vincular_ingredientes.py guardar receta.md --catalogo /ruta/catalogo-casa-marisa.json`. Comprueba los enlaces y guarda el JSON sincronizado. Solo incorpora al registro público las fichas que usa la receta. `buscar` permite consultar la copia descargada por nombre, alias o ID.
4. Si el control señala un formato incompatible, corrige el enlace en el maestro antes de generar la ficha. La publicación comprueba de nuevo los enlaces nuevos o modificados. Los enlaces históricos que siguen idénticos se pueden revisar aparte.

El catálogo de autoría devuelve identidad, nombre y alias. Las existencias, compras, traslados y preferencias por casa siguen en Casa Marisa.

## Recetas1.1

El nombre de un ingrediente es el texto para cocinar; `catalogo_ref` es su identidad. «Boniato pelado» conserva nombre, cantidad y unidad y enlaza con Boniato. `ingredientes_basicos` enumera IDs existentes; los básicos se deciden por receta. En `ingredientes_basicos_opciones`, `ingredientes` y `sustituye` también usan IDs; cada sustitución debe apuntar a un básico de la receta.

Una línea como sal y pimienta se separa en dos ingredientes. Conservar condiciones y no inventar cantidades. Los pasos y la presentación pueden seguir agrupándolos. Actualizar las referencias por índice de `condimentos_opciones` cuando cambie el orden o número de líneas.

## Alternativas

`alternativas` contiene objetos con nombre, catalogo_ref y atributos de cada rama; `seleccion: "una"` expresa exclusión mutua. No indica que se haya seleccionado una rama. La elección concreta corresponde a la preparación del menú. Si el grupo carece de catalogo_ref propio, sus identidades son las ramas; si tiene referencia propia, esa referencia es el ingrediente base y las ramas sus sustituciones. No se suman las ramas a la base.

«Agua o caldo de pollo» conserva su texto y condición, con dos ramas. El agua no genera necesidad y el caldo solo cuenta si se elige. Una cantidad común pertenece al grupo, no se duplica en las ramas. Los productos preferidos de una rama no se heredan en otra. Las anotaciones de condimentos conservan el papel local y su origen.

## Exportación y compatibilidad

El exportador acepta1.0 y1.1. Para1.0 mantiene la salida previa. Para1.1 valida todas las referencias contra el registro del mismo commit; conserva los IDs en los ingredientes fuente y catalogueMetadata y proyecta shoppingMetadata por nombres para consumidores anteriores. Esta proyección no elige opciones ni migra preparaciones guardadas. El transporte conserva schemaVersion1; las aplicaciones que quieran usar los IDs como identidad propia necesitan integración específica.

Conservar maestros YAML y JSON sincronizados. Estos metadatos no añaden propiedades no estándar a Schema.org ni cambian la presentación culinaria o su fecha. No publicar una ficha1.1 sin registro y exportador compatibles.
