# Shot plan v3: one entry per paragraph; 'beats' change the shot when a word is spoken.
# r = reaction ('pose'|'expr', name), rd = reaction seconds ('all' = whole shot)
# bg: e = estudio, s = estudio sin luna, o = observatorio
# img = support illustration, diag = animated diagram, pizarra = text on the chalkboard
NAVY, ORANGE, WHITE = (34, 37, 78), (240, 128, 50), (255, 255, 255)

PLAN = [
    # 1. gancho
    dict(bg='e', moon=(-1.6, -0.4, 'out'), after='asustado_alas', tail=1.3, shots=[
        dict(r=('pose', 'linterna_arriba'), rd='all', beats=[
            ('dinosaurios', dict(img='dinosaurios')),
            ('vida', dict(img='tierra_antigua', zoom=1.1)),
            ('Todas', dict(mira='arriba')),
        ]),
        dict(mira='arriba'),
    ]),
    # 2. presentación
    dict(bg='s', walkin=2.0, shots=[
        dict(r=('pose', 'explicando'), rd=4.2, card='!Nocto Explica', cd=2.1),
        dict(gesto='abrir', beats=[
            ('Sin', dict(r=('expr', 'confundido'), rd='all')),
            ('simplemente', dict(img='noche_sin_luna_v')),
        ]),
        dict(r=('expr', 'misterioso'), rd='all'),
    ]),
    # 3. la primera noche
    dict(bg='s', shots=[
        dict(r=('expr', 'curioso'), rd=1.6, beats=[('oscuridad', dict(dark=0.55, mira='arriba'))]),
        dict(img='fases_luna', focus=(0.5, 0.1), zoom=1.3, card='La Luna refleja la luz del Sol', beats=[
            ('Y', dict(img='luz_luna_v')),
            ('sombra', dict(img='luz_luna_v', zoom=1.25, focus=(0.5, 0.9))),
        ]),
        dict(img='noche_sin_luna_v', card='Sin Luna: noches mucho más oscuras', beats=[
            ('Caminar', dict(dark=0.6, r=('expr', 'asustado'), rd='all')),
        ]),
        dict(r=('expr', 'feliz'), rd='all', beats=[
            ('astrónomos', dict(img='astronomo_v', card='Miles de estrellas más')),
        ]),
        dict(r=('expr', 'misterioso'), rd='all'),
    ]),
    # 4. mareas
    dict(bg='o', shots=[
        dict(gesto='abrir', beats=[
            ('mareas', dict(img='mareas', focus=(0.55, 0.2))),
            ('culpable', dict(diag='mareas')),
        ]),
        dict(diag='mareas', card='La gravedad de la Luna jala el agua', beats=[
            ('imán', dict(r=('pose', 'senalando'), rd='all', card='Como un imán gigante')),
            ('Sol', dict(diag='mareas')),
        ]),
        dict(diag='mareas', modo='sin_luna', beats=[
            ('tercera', dict(pizarra='Mareas sin Luna:\n≈ 1/3', psize=72)),
        ]),
        dict(img='marea_baja', beats=[
            ('cangrejos', dict(img='mareas', focus=(0.7, 0.95), zoom=1.3, card='Cangrejos, estrellas de mar, caracoles, aves...')),
            ('hogar', dict(r=('expr', 'asustado'), rd='all')),
        ]),
    ]),
    # 5. animales
    dict(bg='s', shots=[
        dict(r=('pose', 'pensando'), rd='all'),
        dict(mira='arriba', card='La Luna: reloj y brújula de muchos animales'),
        dict(img='corales', card='Los corales se reproducen después de la luna llena', beats=[
            ('miles', dict(img='corales', zoom=1.3, focus=(0.5, 0.2))),
        ]),
        dict(img='tortugas', focus=(0.5, 0.7), card='Tortugas bebé: buscan el horizonte más brillante'),
        dict(img='escarabajo', focus=(0.6, 0.6), card='Escarabajos: se guían con la Luna y las estrellas'),
        dict(r=('expr', 'asustado'), rd='all', shake=True),
        dict(gesto='saludo', card='¡Suscríbete!', accent=True),
    ]),
    # 6. los días
    dict(bg='s', shots=[
        dict(r=('expr', 'misterioso'), rd='all'),
        dict(gesto='abrir', beats=[
            ('mareas', dict(diag='reloj', modo='giro')),
            ('dos', dict(pizarra='El día se alarga\n+2 milésimas de segundo por siglo', psize=54)),
        ]),
        dict(r=('expr', 'confundido'), rd='all', beats=[('millones', dict(gesto='abrir'))]),
        dict(img='tierra_antigua', card='Hace 600 millones de años', beats=[
            ('veintidós', dict(diag='reloj', modo='22')),
            ('dinosaurios', dict(img='dinosaurios', card='Días un poquito más cortos que hoy')),
        ]),
        dict(gesto='abrir', beats=[('veinticuatro', dict(diag='reloj', modo='24'))]),
    ]),
    # 7. el gran peligro
    dict(bg='o', shots=[
        dict(r=('expr', 'misterioso'), rd='all'),
        dict(diag='inclinacion', beats=[
            ('primavera', dict(card='Por eso hay estaciones', diag='inclinacion')),
        ]),
        dict(r=('pose', 'explicando'), rd=2.4, beats=[('trompo', dict(img='trompo'))]),
        dict(diag='inclinacion', modo='caos', beats=[
            ('locura', dict(img='clima_extremo', shake=True)),
        ]),
        dict(r=('expr', 'confundido'), rd='all', beats=[
            ('Marte', dict(img='marte', focus=(0.35, 0.5), card='Marte: su inclinación ha cambiado muchísimo')),
            ('científicos', dict(img='marte', zoom=1.45, focus=(0.3, 0.35))),
        ]),
        dict(r=('expr', 'feliz'), rd=2.4, card='Tardaría miles o millones de años'),
    ]),
    # 8. lo que perderíamos
    dict(bg='s', shots=[
        dict(r=('expr', 'pensativo'), rd='all'),
        dict(img='eclipse', focus=(0.45, 0.2), card='Adiós a los eclipses totales de Sol'),
        dict(pizarra='"Mes" viene de la Luna', psize=70, beats=[
            ('fases', dict(img='fases_luna')),
            ('Semana', dict(img='ano_nuevo_chino', card='Semana Santa, Ramadán, Año Nuevo Chino')),
        ]),
        dict(r=('pose', 'linterna_arriba'), rd='all', beats=[
            ('Doce', dict(img='huella', focus=(0.5, 0.0), zoom=1.7, card='12 personas caminaron sobre la Luna')),
        ]),
    ]),
    # 9. giro final y cierre
    dict(bg='e', moon=(0.0, 0.01, 'in'), shots=[
        dict(r=('expr', 'sorprendido'), rd='all'),
        dict(img='luna_alejandose', card='La Luna se está alejando... de verdad'),
        dict(diag='distancia', beats=[
            ('cuatro', dict(pizarra='~4 cm por año\n(lo que crecen tus uñas)', psize=60)),
        ]),
        dict(gesto='abrir', beats=[
            ('seiscientos', dict(img='eclipse', focus=(0.45, 0.2), card='En ~600 millones de años: no más eclipses totales')),
            ('eclipses', dict(img='eclipse', zoom=1.5, focus=(0.45, 0.1))),
        ]),
        dict(mira='arriba', beats=[('salúdala', dict(gesto='saludo', mira='arriba'))]),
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
