# Fuentes que se pueden usar

Revisión del 15 de diciembre de 2026. Describe lo que dicen las condiciones publicadas por cada fuente; **no es asesoramiento jurídico**. Cada conclusión favorable la comprobó una segunda revisión independiente.

> **Decisión del 16 de diciembre de 2026.** A estas 21 fuentes se suma GDELT, una base de datos abierta que aporta titulares y enlaces de prensa de todo el mundo, solo para uso privado y con las ediciones cifradas. El criterio para elegir los medios está en `config/medios.yaml`. El apartado 5 de este documento se calculó antes de esa decisión y ya no vale.

## 1. Resultado

- **Ningún periódico de la lista original queda autorizado con seguridad.** Tampoco la gran prensa revisada como alternativa: CNBC, AP, BBC, The Guardian, El País, EFE, RTVE y otros.
- **Pasan el filtro 21 fuentes, con 28 feeds que funcionan.** Casi todas son organismos oficiales, universidades y medios con licencia abierta.
- **Volumen:** 66 entradas en las últimas 24 horas, frente a unas 850 con la lista original. Muchas no serán relevantes.
- Ninguna de estas condiciones menciona expresamente el envío de textos a una IA. Se apoyan en permisos generales de reutilización o de uso personal.

## 2. Fuentes compatibles

**Abierta**: una licencia o permiso cubre la reutilización y la adaptación, también en una app pública si se cumplen las condiciones. **Privada**: solo con uso personal; habría que pedir permiso antes de hacer pública la app.

| Región | Fuente | Qué aporta | Uso | Últimas 24 h | Condiciones |
|---|---|---|---|---|---|
| Europa | elDiario.es (Economía) | Economía española y europea, en español | Abierta | 14 | CC BY-NC: sin uso comercial. Descartar lo firmado por agencias o The Guardian |
| Europa | BCE | Notas de prensa y estadísticas, solo titulares | Abierta | 0 | Citar e indicar los cambios. Sin discursos ni blog |
| Europa | Comisión Europea | Notas de prensa de todas las áreas | Abierta | 10 | CC BY 4.0 |
| Europa | Parlamento Europeo | Comisión de Asuntos Económicos | Privada | 4 | Crédito, enlace y aviso de traducción |
| Europa | INE | Datos de España | Abierta | Sin fecha | CC BY 4.0 |
| Europa | Banco de España | Notas y datos | Privada | 2 | Citar |
| Europa | Blogs de la LSE | Análisis académico: empresa, Europa, Reino Unido, EE. UU. y África | Abierta | 2 | CC BY 4.0 |
| Europa | Climática | Clima y energía, en español | Abierta | 1 | CC BY-SA. Prohíbe entrenar IA con sus textos |
| Norteamérica | Reserva Federal | Decisiones, discursos y estudios | Abierta | 2 | Dominio público |
| Norteamérica | Statistics Canada | Datos de Canadá | Abierta | 7 | Aviso «Adapted from…» |
| Norteamérica | Tax Foundation | Impuestos y aranceles | Abierta | 5 | CC BY-NC. Centro con postura propia (a favor de bajar impuestos): se etiquetará |
| Latinoamérica | Agência Brasil (Economía) | Economía brasileña | Privada | 8 | Solo lo firmado por la agencia. No menciona la traducción: es de las más dudosas |
| Latinoamérica | Banco Central do Brasil | Notas de prensa | Privada | 1 | No alterar el sentido |
| Latinoamérica | INEGI | Datos de México | Abierta | 0 | Citar e indicar los cambios |
| Latinoamérica | Banxico | Tipo de interés oficial | Abierta | 1 | Citar |
| Asia | Oficina Nacional de Estadística de China | Datos oficiales, en chino | Privada | 7 | No alterar el sentido. Fuente estatal |
| Asia | Departamento de Estadística de Hong Kong | Datos de Hong Kong | Abierta | 0 | Citar e indicar los cambios |
| Asia | 360info | Análisis académico, sobre todo de India | Abierta | 1 | CC BY 4.0 |
| Global | BIS | Notas de prensa | Privada | 1 | Extractos breves y aviso de traducción |
| Global | Global Voices (Economía) | Países en desarrollo | Abierta | 0 | CC BY. Agradecen un aviso si se usa con frecuencia |
| Global | SciDev.Net | Ciencia y desarrollo | Abierta | 0 | CC BY |

*CC BY, CC BY-NC y CC BY-SA son licencias Creative Commons: permiten reutilizar y adaptar si se cita al autor. NC excluye el uso comercial; SA obliga a compartir las adaptaciones con la misma licencia.*

### Qué añade esto a la app

Cada noticia mostrará autor (si consta), medio, enlace, licencia y el aviso «Resumen y traducción hechos con IA». Solo se usa la entradilla, aunque el feed traiga el texto completo.

### Consecuencias para lo que pediste

- **Regiones flojas:** África queda con una sola fuente regular y Oceanía, sin ninguna. Oriente Medio tampoco tiene.
- **«Cubierta por 7 medios en 4 regiones»:** apenas se dará con fuentes tan distintas.
- **Menos actualidad empresarial:** habrá datos, decisiones y análisis, pero pocos resultados de empresas o noticias de última hora.
- **Lo que sí encaja bien:** bancos centrales, inflación, empleo, impuestos, comercio, agenda de la semana y previsiones comprobables con datos oficiales.

## 3. Candidatas a pedir permiso

| Fuente | Por qué interesa | Qué falta |
|---|---|---|
| Tagesschau (Alemania) | Gran medio; permite el uso privado de su RSS | Aclarar su reserva sobre el análisis automatizado |
| El Salto (España) | Textos con licencia CC | Su aviso legal la contradice |
| Focus Taiwan (Taiwán) | Agencia de noticias, en inglés | No publica condiciones |
| allAfrica | Cubre toda África | Muchos artículos son de terceros |
| Premium Times (Nigeria) y Capital FM (Kenia) | Permiten el uso personal | Confirmar traducción y resumen |
| Eurostat | Licencia abierta y datos clave | Invita a usar su RSS, pero su web lo cierra a programas |
| OMC | Permite el uso no comercial | Solo hay que informarles antes |
| Banco de Japón | Permite reproducir | Confirmar si resumir es «alterar» |
| Tu lista original | Es lo que querías leer | Permiso o licencia; puede ser de pago o no llegar |

### Correo en español

> Asunto: Permiso para usar su RSS en una app familiar
>
> Hola:
>
> Estoy preparando una aplicación gratuita y sin publicidad para uso privado de dos personas de mi familia. Cada mañana leería el RSS público de [MEDIO] y tomaría solo el titular, la entradilla, la fecha y el enlace. Un servicio de inteligencia artificial traduciría el titular y redactaría un resumen propio de dos o tres frases. Cada noticia mostraría el nombre del medio y el enlace al original. No se accede al texto completo ni se usa el contenido para entrenar modelos.
>
> ¿Lo autorizan? ¿Con qué condiciones? Si más adelante la abriera al público, volvería a pedirles permiso.
>
> Gracias y un saludo,
> [TU NOMBRE]

### Correo en inglés

> Subject: Permission to use your RSS feed in a private family app
>
> Hello,
>
> I am building a free, ad-free app for private use by two members of my family. Each morning it would read the public RSS feed of [OUTLET] and take only the headline, standfirst, date and link. An AI service would translate the headline into Spanish and write its own two- or three-sentence summary. Every item would show your name and a link to the original. It does not access full articles, and your content would not be used to train AI models.
>
> Would you allow this, and under what conditions? If I ever opened the app to the public, I would ask you again first.
>
> Thank you,
> [YOUR NAME]

Antes de enviarlos hay que confirmar en las condiciones de la API de Claude que no se entrena con los datos enviados. También afecta a Climática.

## 4. Páginas que no se pudieron leer

Estas webs no se dejaron leer. Mientras nadie revise sus condiciones, quedan fuera.

| Fuente | Dónde empezar |
|---|---|
| Financial Times | <https://help.ft.com/legal/copyright-policy/> |
| Les Echos | <https://www.lesechos.fr/cgu> |
| Expansión | <https://www.expansion.com/rss/> (aviso legal, al pie) |
| Valor Econômico | <https://valor.globo.com/> (al pie) |
| El Economista (México) | <https://www.eleconomista.com.mx/rss.html> |
| The Economic Times | <https://economictimes.indiatimes.com/rss.cms> |
| The Business Times | <https://www.businesstimes.com.sg/rss-feeds> |
| AFR y Sydney Morning Herald | <https://www.smh.com.au/rssheadlines> |
| The Japan Times | <https://www.japantimes.co.jp/> (al pie) |
| Estadística laboral de EE. UU. (BLS) | <https://www.bls.gov/opub/copyright-information.htm> |

El Banco de Canadá queda también fuera. Su web rechazó el lector de feeds y uno de los agentes abrió después su página de condiciones con otra herramienta, cosa que no debía hacer. Parecía permitir el uso, pero no se ha tenido en cuenta: habría que leerla a mano.

## 5. Coste con estas fuentes

Cálculo previo con unas 70 entradas y 30 noticias al día:

| | Previsto (en lote) | Sin lote |
|---|---|---|
| Fase 1 | unos 10 $ al mes | unos 14 $ al mes |
| App completa | unos 24 $ al mes | unos 39 $ al mes |

Con el límite de la Console en 50 $ habría margen de sobra.
