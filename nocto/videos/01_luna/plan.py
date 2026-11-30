# Shot plan: one entry per paragraph of each narration part.
# r = reaction ('pose'|'expr', name), rd = reaction seconds ('all' = whole paragraph)
# bg: e = estudio, s = estudio sin luna, o = observatorio
NAVY, ORANGE, WHITE = (34, 37, 78), (240, 128, 50), (255, 255, 255)

PLAN = [
    dict(bg='e', moon=(-1.6, -0.4, 'out'), after='asustado_alas', tail=1.3, shots=[
        dict(r=('pose', 'linterna_arriba'), rd=7.0),
        dict(),
    ]),
    dict(bg='s', walkin=2.0, shots=[
        dict(r=('pose', 'explicando'), rd=4.2, card='!Nocto Explica', cd=2.1),
        dict(gesto='abrir'),
        dict(r=('expr', 'misterioso'), rd='all'),
    ]),
    dict(bg='s', shots=[
        dict(r=('expr', 'curioso'), rd='all'),
        dict(card='La luna llena refleja la luz del Sol... ¡tanto que puedes ver tu sombra!'),
        dict(dark=0.45, card='Sin Luna: noches mucho más oscuras'),
        dict(bg='o', r=('expr', 'feliz'), rd=2.4, card='Los astrónomos verían miles de estrellas más'),
        dict(r=('expr', 'misterioso'), rd='all'),
    ]),
    dict(bg='o', shots=[
        dict(r=('pose', 'senalando'), rd=3.0, card='Las mareas: el mar sube y baja 2 veces al día'),
        dict(img='mareas', focus=(0.55, 0.2), card='La gravedad de la Luna jala el agua de los océanos'),
        dict(pizarra='Mareas sin Luna:\n≈ 1/3', psize=72),
        dict(img='mareas', focus=(0.7, 0.9), card='Cangrejos, estrellas de mar, caracoles, aves...'),
    ]),
    dict(bg='s', shots=[
        dict(r=('pose', 'pensando'), rd='all'),
        dict(mira='arriba', card='La Luna: reloj y brújula de muchos animales'),
        dict(img='corales', card='Gran Barrera de Coral: los corales se reproducen después de la luna llena'),
        dict(img='tortugas', focus=(0.5, 0.7), card='Tortugas bebé: buscan el horizonte más brillante'),
        dict(img='escarabajo', focus=(0.6, 0.6), card='Escarabajos: se guían con la Luna y las estrellas'),
        dict(r=('expr', 'asustado'), rd='all', shake=True),
        dict(gesto='saludo', card='¡Suscríbete!', accent=True),
    ]),
    dict(bg='s', shots=[
        dict(r=('expr', 'misterioso'), rd='all'),
        dict(pizarra='El día se alarga\n+2 milésimas de segundo por siglo', psize=54),
        dict(r=('expr', 'confundido'), rd='all'),
        dict(pizarra='Hace 600 millones de años:\ndías de ~22 horas', psize=54),
        dict(pizarra='Gracias a la Luna:\n24 horas', psize=72),
    ]),
    dict(bg='o', shots=[
        dict(r=('expr', 'misterioso'), rd='all'),
        dict(img='tierra_inclinada', card='La Tierra está inclinada ~23°: por eso hay estaciones'),
        dict(r=('pose', 'explicando'), rd=3.0, card='La Luna: la mano que sostiene el trompo'),
        dict(r=('pose', 'asustado_alas'), rd=3.0, shake=True, card='Clima extremo... durante miles de años'),
        dict(img='marte', focus=(0.35, 0.5), card='Marte: sin una luna grande, su inclinación ha cambiado muchísimo'),
        dict(r=('expr', 'feliz'), rd=2.4, card='Tardaría miles o millones de años'),
    ]),
    dict(bg='s', shots=[
        dict(r=('expr', 'pensativo'), rd='all'),
        dict(img='eclipse', focus=(0.45, 0.2), card='Adiós a los eclipses totales de Sol'),
        dict(card='La palabra "mes" viene de la Luna'),
        dict(r=('pose', 'linterna_arriba'), rd=3.0, card='12 personas caminaron sobre la Luna'),
    ]),
    dict(bg='e', moon=(0.0, 0.01, 'in'), shots=[
        dict(r=('expr', 'sorprendido'), rd='all'),
        dict(mira='arriba', card='La Luna se está alejando... de verdad'),
        dict(pizarra='Se aleja\n~4 cm por año', psize=76),
        dict(img='eclipse', focus=(0.45, 0.2), card='En ~600 millones de años: no más eclipses totales'),
        dict(r=('pose', 'linterna_arriba'), rd='all'),
        dict(r=('pose', 'senalando'), rd=2.6, card='¿Qué extrañarías de la Luna? ¡Dímelo en los comentarios!'),
        dict(gesto='abrir', card='Próximo video: ¿Qué pasa si dejas de dormir?', accent=True),
        dict(gesto='saludo'),
    ]),
]

TITLE = dict(dur=3.0, expr='sorprendido', lines=[
    ('¿QUÉ PASARÍA SI', WHITE, 120),
    ('LA LUNA', ORANGE, 170),
    ('DESAPARECIERA?', WHITE, 120),
])

END = dict(dur=8.0, pose='volando', lines=[
    ('¡Gracias por ver!', WHITE, 110, 120),
    ('Nos vemos en la próxima noche', ORANGE, 64, 260),
])
