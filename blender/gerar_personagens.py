"""Executado pelo Blender em modo batch. As referências ficam fora do repositório."""

import argparse
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector

TAU = math.tau


def material(name, color, roughness=.55, metallic=0, emission=0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color, 1)
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Metallic"].default_value = metallic
    shader.inputs["Emission Color"].default_value = (*color, 1)
    shader.inputs["Emission Strength"].default_value = emission
    return mat


def finish(obj, name, mat):
    obj.name = name
    obj.data.materials.append(mat)
    if obj.type == 'MESH':
        for face in obj.data.polygons:
            face.use_smooth = True
    return obj


def mesh(name, vertices, faces, mat):
    data = bpy.data.meshes.new(name)
    data.from_pydata(vertices, [], faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    return finish(obj, name, mat)


def ellipsoid(name, location, scale, mat):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, location=location)
    obj = bpy.context.object
    obj.scale = scale
    return finish(obj, name, mat)


def rounded_box(name, location, size, radius, mat):
    bpy.ops.mesh.primitive_cube_add(size=1, location=location)
    obj = bpy.context.object
    obj.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bevel = obj.modifiers.new("Arestas arredondadas", 'BEVEL')
    bevel.width = radius
    bevel.segments = 4
    obj.modifiers.new("Normais ponderadas", 'WEIGHTED_NORMAL')
    return finish(obj, name, mat)


def segment(name, start, end, radius, mat, end_radius=None):
    axis = Vector(end) - Vector(start)
    bpy.ops.mesh.primitive_cone_add(
        vertices=32, radius1=radius, radius2=radius if end_radius is None else end_radius,
        depth=axis.length, location=(Vector(end) + Vector(start)) / 2,
    )
    obj = bpy.context.object
    obj.rotation_euler = axis.to_track_quat('Z', 'Y').to_euler()
    bevel = obj.modifiers.new("Arestas suaves", 'BEVEL')
    bevel.width = min(.012, radius / 5)
    bevel.segments = 3
    obj.modifiers.new("Normais ponderadas", 'WEIGHTED_NORMAL')
    return finish(obj, name, mat)


def capsule(name, start, end, width, depth, mat):
    axis = Vector(end) - Vector(start)
    obj = ellipsoid(name, (Vector(end) + Vector(start)) / 2, (width, depth, axis.length / 2), mat)
    obj.rotation_euler = axis.to_track_quat('Z', 'Y').to_euler()
    return obj


def line(name, points, radius, mat):
    data = bpy.data.curves.new(name, 'CURVE')
    data.dimensions = '3D'
    data.bevel_depth = radius
    data.bevel_resolution = 3
    spline = data.splines.new('BEZIER')
    spline.bezier_points.add(len(points) - 1)
    for point, xyz in zip(spline.bezier_points, points):
        point.co = xyz
        point.handle_left_type = point.handle_right_type = 'AUTO'
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    return finish(obj, name, mat)


def connect_rings(name, rings, mat):
    count = len(rings[0])
    faces = [
        (row * count + i, row * count + (i + 1) % count,
         (row + 1) * count + (i + 1) % count, (row + 1) * count + i)
        for row in range(len(rings) - 1)
        for i in range(count)
    ]
    faces.insert(0, tuple(reversed(range(count))))
    faces.append(tuple(range((len(rings) - 1) * count, len(rings) * count)))
    return mesh(name, [point for ring in rings for point in ring], faces, mat)


def loft(name, rows, mat, smooth=True, power=1):
    # Cada linha descreve altura, centro X/Y e raios X/Y.
    rings = [
        [(x + rx * signed_power(math.sin(t), power),
          y - ry * signed_power(math.cos(t), power), z)
         for t in (TAU * i / 48 for i in range(48))]
        for z, x, y, rx, ry in rows
    ]
    obj = connect_rings(name, rings, mat)
    if smooth:
        smooth_surface = obj.modifiers.new("Subdivisão", 'SUBSURF')
        smooth_surface.levels = 2
    return obj


def signed_power(value, power):
    return math.copysign(abs(value) ** power, value)


def text_label(name, value, location, size, mat):
    data = bpy.data.curves.new(name, 'FONT')
    data.body = value
    data.align_x = 'CENTER'
    data.align_y = 'CENTER'
    data.size = size
    data.extrude = .00025
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.location = location
    obj.rotation_euler.x = math.pi / 2
    return finish(obj, name, mat)


def victor():
    skin = material("Pele · bronze", (.47, .247, .155), .57)
    warm_skin = material("Pele · sombra quente", (.31, .127, .083), .68)
    lip = material("Lábios", (.35, .15, .12))
    shirt = material("Malha preta", (.015, .018, .022), .91)
    rib = material("Costuras da camiseta", (.027, .032, .038), .87)
    jeans = material("Jeans índigo", (.021, .042, .087), .89)
    denim_thread = material("Costuras do jeans", (.045, .073, .12), .88)
    rubber = material("Solado de borracha", (.012, .014, .018), .82)
    trainer = material("Tênis preto", (.027, .03, .038), .65)
    lace = material("Cadarço", (.052, .056, .065), .9)
    hair = material("Cabelo raspado", (.032, .022, .017), .94)
    beard = material("Barba curta", (.215, .106, .065), .93)
    white = material("Esclera", (.73, .61, .51), .24)
    iris = material("Íris castanha", (.085, .039, .019), .24)
    pupil = material("Pupila", (.009, .007, .005), .16)
    glint = material("Reflexo dos olhos", (.9, .87, .78), .2)

    loft("Camiseta", [
        (1.10, 0, .014, .232, .132), (1.13, 0, .014, .24, .138),
        (1.24, 0, .021, .231, .142), (1.42, 0, .024, .268, .158),
        (1.57, 0, .018, .322, .169), (1.68, 0, .02, .339, .147),
        (1.748, 0, .021, .266, .13), (1.785, 0, .017, .115, .093),
    ], shirt, power=.82)
    loft("Barra da camiseta", [(1.115, 0, .014, .241, .138), (1.133, 0, .014, .242, .139)], rib, False)
    ellipsoid("Quadril", (0, .027, 1.084), (.232, .128, .137), jeans)
    for side in (-1, 1):
        loft(f"Perna {side}", [
            (.144, side*.145, .02, .074, .065), (.172, side*.144, .032, .08, .077),
            (.225, side*.139, .036, .077, .076), (.373, side*.137, .034, .091, .09),
            (.533, side*.129, .02, .087, .091), (.644, side*.123, .021, .10, .104),
            (.838, side*.116, .022, .112, .123), (1.071, side*.105, .023, .125, .128),
            (1.128, side*.101, .024, .111, .114),
        ], jeans)
        line(f"Costura externa {side}", [(side*x, y, z) for x, y, z in
             [(.218, .011, .178), (.223, .025, .37), (.214, .008, .55), (.222, .005, .72),
              (.226, .018, .93), (.232, .016, 1.07)]], .0021, denim_thread)
        line(f"Bolso {side}", [(side*.142, -.101, 1.11), (side*.175, -.093, 1.063),
                              (side*.216, -.05, 1.027)], .0032, denim_thread)
        shoe = rounded_box(f"Solado {side}", (side*.146, -.061, .036), (.168, .304, .063), .03, rubber)
        shoe.rotation_euler.z = side * .115
        loft(f"Tênis {side}", [
            (.057, side*.146, -.062, .079, .146), (.074, side*.146, -.065, .082, .15),
            (.098, side*.145, -.055, .081, .144), (.121, side*.145, -.018, .074, .104),
            (.147, side*.145, .004, .067, .071), (.16, side*.145, .012, .062, .058),
        ], trainer, power=.8)
        for i in range(4):
            y = -.082 - i*.018
            z = .139 - i*.006
            line(f"Cadarço {side} {i}", [(side*.145-.027, y, z), (side*.145, y+.004, z+.005),
                                       (side*.145+.027, y+.009, z-.001)], .004, lace)

        loft(f"Manga {side}", [
            (1.464, side*.327, .014, .091, .097), (1.485, side*.329, .014, .095, .105),
            (1.586, side*.305, .02, .117, .12), (1.672, side*.279, .02, .109, .108),
            (1.713, side*.25, .025, .074, .086),
        ], shirt)
        loft(f"Bainha da manga {side}", [(1.464, side*.328, .014, .091, .097),
                                        (1.475, side*.329, .014, .094, .101)], rib, False)
        loft(f"Braço {side}", [
            (1.004, side*.391, -.023, .044, .037), (1.063, side*.393, -.018, .048, .043),
            (1.15, side*.385, -.004, .059, .055), (1.24, side*.371, .014, .066, .064),
            (1.302, side*.358, .025, .064, .064), (1.382, side*.348, .017, .077, .08),
            (1.455, side*.338, .014, .088, .089), (1.515, side*.329, .011, .078, .083),
        ], skin)
        ellipsoid(f"Mão {side}", (side*.392, -.028, .974), (.046, .037, .069), skin)
        capsule(f"Polegar {side}", (side*.369, -.052, 1.005), (side*.345, -.062, .933), .018, .018, skin)
        for i, length in enumerate((.066, .079, .074, .059)):
            x = side*(.367 + i*.017)
            z = .952 + abs(i-1)*.003
            capsule(f"Dedo {side} {i}", (x, -.04, z+.021), (x-side*.006, -.045, z-length+.026),
                    .0125, .014, skin)

    loft("Pescoço", [(1.72, 0, .012, .115, .097), (1.774, 0, .01, .108, .097),
                     (1.864, 0, .017, .092, .089), (1.932, 0, .024, .111, .094)], skin)
    line("Gola canelada",
         [(.121*math.sin(t), .017-.105*math.cos(t), 1.775-.021*math.cos(t))
          for t in (TAU*i/24 for i in range(25))], .011, rib)

    profile = [
        (1.841, .025, -.064, .04), (1.86, .07, -.042, .074),
        (1.889, .109, -.014, .105), (1.924, .134, .005, .124),
        (1.968, .144, .015, .135), (2.013, .151, .016, .135),
        (2.059, .151, .021, .132), (2.107, .148, .026, .134),
        (2.151, .146, .029, .135), (2.2, .139, .032, .133),
        (2.246, .119, .035, .116), (2.282, .087, .037, .092),
        (2.307, .048, .039, .051), (2.313, .007, .04, .007),
    ]

    def head_profile(z):
        for before, after in zip(profile, profile[1:]):
            if z <= after[0]:
                amount = (z-before[0]) / (after[0]-before[0])
                return [a+(b-a)*amount for a, b in zip(before[1:], after[1:])]
        return profile[-1][1:]

    def front(x, z):
        width, y, depth = head_profile(z)
        return y - depth * max(0, 1-abs(x/width)**(2/.9))**.45

    loft("Cabeça", [(z, 0, y, w, d) for z, w, y, d in profile], skin, smooth=False, power=.9)
    cap_rings = []
    for row in range(32):
        ring = []
        for i in range(96):
            angle = TAU*i/96
            facing = math.cos(angle)
            hairline = 2.082 + .118*facing + .019*max(0, facing)
            z = hairline + (profile[-1][0]-hairline)*row/31
            width, y, depth = head_profile(z)
            ring.append(((width+.0038)*signed_power(math.sin(angle), .9),
                         y-(depth+.0038)*signed_power(facing, .9), z+.0036))
        cap_rings.append(ring)
    connect_rings("Cabelo curto", cap_rings, hair)

    for side in (-1, 1):
        ear = ellipsoid(f"Orelha {side}", (side*.148, .014, 2.025), (.031, .024, .054), skin)
        ear.rotation_euler.y = side*.15
        ellipsoid(f"Concha da orelha {side}", (side*.163, -.004, 2.026), (.013, .007, .03), warm_skin)
        ellipsoid(f"Lóbulo {side}", (side*.155, .003, 1.989), (.016, .016, .017), skin)
        x, z = side*.06, 2.061
        y = front(x, z)
        ellipsoid(f"Olho {side}", (x, y-.001, z), (.034, .012, .013), white)
        ellipsoid(f"Íris {side}", (x, y-.012, z), (.013, .004, .0115), iris)
        ellipsoid(f"Pupila {side}", (x, y-.016, z), (.0065, .0015, .0065), pupil)
        ellipsoid(f"Reflexo {side}", (x-.003, y-.018, z+.004), (.0025, .0011, .0025), glint)
        for label, height, mat in (("superior", .013, beard), ("inferior", -.012, warm_skin)):
            points = []
            for i in range(7):
                t = -1+i/3
                px = x+.034*t
                pz = z + height*math.sqrt(max(0, 1-t*t)) - side*t*.002
                points.append((px, front(px, pz)-.005, pz))
            line(f"Pálpebra {label} {side}", points, .0034, mat)
        line(f"Sobrancelha {side}",
             [(side*dx, front(side*dx, dz)-.007, dz) for dx, dz in
              [(.024, 2.092), (.046, 2.101), (.071, 2.102), (.096, 2.094), (.109, 2.087)]],
             .0065, hair)

    capsule("Ponte nasal", (0, -.12, 2.095), (0, -.159, 1.994), .024, .022, skin)
    ellipsoid("Ponta do nariz", (0, -.158, 2.001), (.029, .028, .025), skin)
    for side in (-1, 1):
        ellipsoid(f"Asa nasal {side}", (side*.021, -.14, 1.989), (.016, .021, .012), skin)
        ellipsoid(f"Narina {side}", (side*.017, -.157, 1.983), (.008, .008, .0031), warm_skin)
    line("Lábio superior", [(-.044,-.122,1.941),(-.023,-.133,1.948),(0,-.139,1.945),
                           (.023,-.133,1.948),(.044,-.122,1.941)], .0065, lip)
    line("Lábio inferior", [(-.041,-.122,1.941),(-.018,-.135,1.935),(0,-.14,1.933),
                           (.018,-.135,1.935),(.041,-.122,1.941)], .007, lip)
    line("Linha da boca", [(-.043,-.126,1.941),(-.022,-.14,1.942),(0,-.146,1.94),
                          (.022,-.14,1.942),(.043,-.126,1.941)], .002, warm_skin)

    rng = random.Random(31)
    vertices, faces = [], []
    for _ in range(4100):
        x, z = rng.uniform(-.144, .144), rng.uniform(1.86, 2.052)
        chin = z < 1.907 and abs(x) < .101 and z > 1.861 + 3.7*x*x
        jaw = .079 < abs(x) < .14 and 1.882 + abs(x)*.28 < z < 1.941 + abs(x)*.61
        mustache = .009 < abs(x) < .059 and 1.955-abs(x)*.18 < z < 1.971-abs(x)*.28
        if not (chin or jaw or mustache):
            continue
        y = front(x, z)
        if y > -.037:
            continue
        r = rng.uniform(.00045, .00115)
        index = len(vertices)
        for px, pz in [(x-r,z-r), (x+r,z-r), (x+r,z+r*1.4), (x-r,z+r*1.4)]:
            vertices.append((px, front(px, pz)-.0008, pz))
        faces.append((index, index+1, index+2, index+3))
    mesh("Textura geométrica da barba", vertices, faces, beard)


def domed_mask(name, center_z, width, height, front_y, sag, back, mat):
    # A curvatura compartilhada mantém o vidro encaixado nos anéis da moldura.
    profile = [(.90, back), (.982, back * .65), (.998, .029), (1, .011)]
    profile.extend((r / 36, 0) for r in reversed(range(1, 37)))
    rings = []
    for radius, offset in profile:
        ring = []
        for i in range(96):
            theta = -TAU * i / 96
            ring.append((width * radius * signed_power(math.sin(theta), .70),
                         front_y + sag * radius**2 + offset,
                         center_z + height * radius * signed_power(math.cos(theta), .70)))
        rings.append(ring)
    return connect_rings(name, rings, mat)


def severino():
    porcelain = material("Carcaça branca acetinada", (.84, .855, .87), .29, .04)
    inset = material("Inserções em polímero cinza claro", (.57, .59, .62), .37, .08)
    seal = material("Vedações cinza", (.24, .26, .28), .48)
    alloy = material("Alumínio com acabamento fosco", (.47, .49, .52), .38, .44)
    joint = material("Articulações de grafite", (.12, .135, .15), .45, .22)
    glass = material("Vidro preto do visor", (.003, .006, .011), .22, .03)
    led = material("Azul do visor", (.001, .065, .14), .72, emission=1.45)
    led.node_tree.nodes.get("Principled BSDF").inputs["Emission Color"].default_value = (.002, .35, .78, 1)
    lanyard = material("Tecido verde do cordão", (.011, .265, .129), .86)
    card = material("Esmalte verde do crachá", (.007, .187, .082), .45)
    ink = material("Impressão branca", (.93, .95, .94), .53)

    loft("Carcaça superior do corpo", [
        (.302, 0, .012, .307, .231), (.322, 0, .012, .328, .252),
        (.38, 0, .014, .344, .263), (.474, 0, .022, .343, .251),
        (.606, 0, .027, .302, .207), (.735, 0, .031, .245, .162),
        (.826, 0, .035, .190, .139), (.864, 0, .035, .176, .133),
    ], porcelain)
    loft("Carcaça inferior do corpo", [
        (.194, 0, .017, .126, .123), (.203, 0, .018, .191, .147),
        (.241, 0, .017, .27, .203), (.303, 0, .014, .312, .235),
        (.346, 0, .012, .336, .257), (.356, 0, .012, .338, .258),
    ], inset)
    segment("Junção do pescoço", (0,.035,.826), (0,.035,.996), .169, joint, .147)
    segment("Faixa verde do pescoço", (0,.035,.866), (0,.035,.913), .178, lanyard, .176)

    for side in (-1, 1):
        segment(f"Tornozelo {side}", (side*.174,.028,.093), (side*.171,.028,.238), .088, seal, .105)
        loft(f"Sola moldada {side}", [
            (.012, side*.173, -.049, .116, .158), (.018, side*.173, -.049, .128, .171),
            (.035, side*.173, -.049, .132, .175), (.047, side*.173, -.049, .129, .173),
        ], seal, power=.82)
        loft(f"Bota arredondada {side}", [
            (.036, side*.173, -.049, .129, .173), (.045, side*.173, -.049, .134, .177),
            (.073, side*.173, -.043, .13, .166), (.108, side*.173, -.028, .115, .14),
            (.145, side*.173, .010, .095, .104), (.161, side*.173, .026, .089, .086),
        ], porcelain, power=.86)
        line(f"Junção da biqueira {side}", [(side*.262,-.178,.063), (side*.232,-.149,.103),
                                            (side*.196,-.107,.128), (side*.151,-.071,.145),
                                            (side*.113,-.054,.148)], .0035, inset)

        shoulder = Vector((side*.265, .030, .746))
        elbow = Vector((side*.412, .014, .567))
        wrist = Vector((side*.487, -.004, .338))
        forearm = wrist - elbow
        pivot = bpy.data.objects.new(f"Pivô do ombro {side}", None)
        bpy.context.collection.objects.link(pivot)
        pivot.location = shoulder
        parts = [
            ellipsoid(f"Encaixe do ombro {side}", shoulder, (.091,.082,.100), seal),
            capsule(f"Braço sob a carcaça {side}", shoulder, elbow, .073, .067, inset),
            segment(f"Luva da junta do braço {side}", shoulder.lerp(elbow, .26),
                    shoulder.lerp(elbow, .82), .078, alloy, .071),
            ellipsoid(f"Junta do cotovelo {side}", elbow, (.077,.073,.076), seal),
            ellipsoid(f"Pino externo do cotovelo {side}", elbow + Vector((side*.053,0,.013)),
                      (.028,.040,.040), inset),
            segment(f"Carcaça cônica do antebraço {side}", elbow.lerp(wrist, .12),
                    elbow.lerp(wrist, .73), .069, porcelain, .104),
            segment(f"Acabamento do punho {side}", elbow.lerp(wrist, .72),
                    elbow.lerp(wrist, .83), .102, inset, .09),
            segment(f"Junta do punho {side}", elbow.lerp(wrist, .82), wrist, .089, seal, .067),
            ellipsoid(f"Encaixe da mão {side}", wrist + forearm*.06, (.052,.046,.048), joint),
            capsule(f"Palma arredondada {side}", wrist - forearm*.06,
                    (side*.515,-.027,.232), .068,.047, inset),
            ellipsoid(f"Junta do polegar {side}", (side*.456,-.040,.278), (.026,.025,.025), seal),
            capsule(f"Capa do polegar {side}", (side*.450,-.041,.27), (side*.432,-.065,.213),
                    .023,.021, porcelain),
        ]
        for i in range(3):
            x = side * (.474 + .034*i)
            z = .243 - .006 * abs(i-1)
            parts.append(ellipsoid(f"Articulação do dedo {side} {i}", (x,-.024,z), (.018,.021,.018), seal))
            parts.append(capsule(f"Capa do dedo {side} {i}", (x,-.026,z-.007),
                                 (x+side*.006,-.038,z-.068+.007*abs(i-1)), .016,.019, porcelain))
        for part in parts:
            part.parent = pivot
            part.location -= shoulder
        if side == -1:
            for frame, degrees in [(1,0),(14,105),(22,95),(30,112),(38,95),(46,105),(62,0)]:
                pivot.rotation_euler.y = math.radians(degrees)
                pivot.keyframe_insert(data_path="rotation_euler", frame=frame)
            pivot.animation_data.action.name = "Aceno"

    head_z = 1.431
    head_y = .045
    head_radius = (.594, .475, .524)

    def casing(theta, latitude, clearance=0):
        rx, ry, rz = (radius + clearance for radius in head_radius)
        cross = signed_power(math.cos(latitude), .88)
        return (rx * cross * signed_power(math.sin(theta), .92),
                head_y - ry * cross * signed_power(math.cos(theta), .92),
                head_z + rz * signed_power(math.sin(latitude), .88))

    rings = [
        [casing(TAU*i/96, latitude) for i in range(96)]
        for latitude in (-math.pi/2+.005+(math.pi-.01)*row/56 for row in range(57))
    ]
    connect_rings("Carcaça principal da cabeça", rings, porcelain)
    mask_z = 1.467
    visor_front = -.543
    domed_mask("Aro branco integrado à carcaça", mask_z, .521, .374, visor_front+.039, .17, .228, porcelain)
    domed_mask("Vedação fina do visor", mask_z, .495, .359, visor_front+.019, .177, .062, seal)
    domed_mask("Vidro curvo do visor", mask_z, .478, .346, visor_front, .181, .037, glass)

    def display_point(x, z):
        ellipse = (abs(x/.478)**(2/.70) + abs((z-mask_z)/.346)**(2/.70))**.70
        return (x, visor_front + .181 * ellipse - .0032, z)

    def face_strip(name, pairs, closed=False):
        vertices = [display_point(*position) for pair in pairs for position in pair]
        count = len(pairs)
        faces = [(2*i, 2*((i+1) % count), 2*((i+1) % count)+1, 2*i+1)
                 for i in range(count if closed else count-1)]
        mesh(name, vertices, faces, led)

    for side in (-1, 1):
        x = .171 * side
        face_strip(f"Ícone do olho {side}", [
            ((x+.054*math.sin(t), 1.470+.092*math.cos(t)),
             (x+.029*math.sin(t), 1.470+.058*math.cos(t)))
            for t in (TAU*i/64 for i in range(64))
        ], closed=True)
        brow = []
        for i in range(32):
            t = i / 31
            x = side * (.128 + .121*t)
            z = 1.657 - .033*t**2
            thickness = .014 * (1-t)**.57 + .002
            brow.append(((x, z-thickness/2), (x, z+thickness/2)))
        face_strip(f"Ícone da sobrancelha {side}", brow)
        ear_z = 1.42
        for name, inner, outer, radius, finish_mat in [
            ("Base do auricular", .535, .612, .160, porcelain),
            ("Vedação do auricular", .602, .624, .141, seal),
            ("Aro do auricular", .614, .641, .131, alloy),
            ("Friso do auricular", .635, .648, .113, porcelain),
            ("Centro do auricular", .643, .657, .101, inset),
        ]:
            segment(f"{name} {side}", (side*inner,.034,ear_z), (side*outer,.034,ear_z), radius, finish_mat)
        line(f"Junta vertical traseira {side}", [
            casing(side*(2.62 - .15*math.cos(t)), t, .001)
            for t in (-1.15+i*.064 for i in range(37))
        ], .0018, seal)
        line(f"Junta lateral da cabeça {side}", [
            casing(side*t, -.39, .001) for t in (1+.084*i for i in range(26))
        ], .0018, seal)
    face_strip("Ícone do sorriso", [
        ((.102*t, 1.321 + .020*t*t - .053*(1-t*t)**.66),
         (.102*t, 1.321 + .020*t*t))
        for t in (-1+i/24 for i in range(49))
    ])

    segment("Soquete da antena", (0,.058,1.946), (0,.058,1.973), .038, porcelain, .031)
    segment("Haste de alumínio da antena", (0,.058,1.969), (0,.061,2.197), .009, alloy, .007)
    ellipsoid("Esfera da antena", (0,.061,2.213), (.042,.042,.043), porcelain)

    rounded_box("Aro do conector traseiro", (.054,.507,1.278), (.130,.038,.069), .022, inset)
    rounded_box("Porta USB-C", (.054,.529,1.278), (.073,.015,.030), .011, joint)
    rounded_box("Lingueta da porta", (.054,.538,1.278), (.054,.005,.006), .002, alloy)
    segment("Parafuso traseiro", (-.067,.511,1.278), (-.067,.527,1.278), .012, alloy)
    line("Fenda do parafuso", [(-.073,.528,1.278),(-.061,.528,1.278)], .0016, joint)
    for i, (z, rear) in enumerate([(.384,.277),(.412,.278),(.441,.276),(.469,.273),(.496,.267)]):
        width = .119 - abs(i-2)*.007
        line(f"Respiro traseiro {i}", [(-width,rear-.017,z),(0,rear,z),(width,rear-.017,z)], .0075, seal)

    for side in (-1, 1):
        line(f"Cordão de tecido {side}", [(side*.133,-.053,.893),(side*.143,-.11,.827),
                                        (side*.089,-.188,.699),(0,-.234,.587)], .014, lanyard)
    rounded_box("Presilha curta", (0,-.244,.559), (.039,.018,.06), .006, alloy)
    rounded_box("Moldura do crachá", (0,-.244,.466), (.289,.032,.173), .013, porcelain)
    rounded_box("Cartão verde", (0,-.264,.465), (.265,.014,.148), .010, card)
    text_label("Letreiro UNIMED", "UNIMED", (-.028,-.273,.477), .036, ink)
    line("Divisa gráfica do crachá", [(.045,-.274,.450),(.045,-.274,.506)], .0015, ink)
    for z, span in [(.495,.010),(.479,.016),(.462,.023)]:
        line(f"Símbolo do crachá {z}", [(.087-span,-.274,z-.017),(.087,-.274,z),
                                       (.087+span,-.274,z-.017)], .0031, ink)


def studio(character, directory):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    detailed = character == "severino"
    scene.cycles.samples = 40 if detailed else 18
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 660 if detailed else 480
    scene.render.resolution_y = 770 if detailed else 560
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.world = bpy.data.worlds.new("Ambiente de estúdio")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = .32
    focus = Vector((0, 0, 1.16))
    bpy.ops.object.camera_add(location=(2.52, -9, 2.10) if detailed else (3.1, -9, 2.85))
    camera = bpy.context.object
    camera.name = "Câmera de apresentação"
    camera.rotation_euler = (focus-camera.location).to_track_quat('-Z', 'Y').to_euler()
    camera.data.type = 'ORTHO'
    camera.data.ortho_scale = 2.58
    scene.camera = camera
    for name, position, power, size, color in [
        ("Luz principal", (2,-4,5), 370, 4, (1,.91,.82)),
        ("Preenchimento", (-3,-1,3), 260, 3, (.69,.83,1)),
        ("Contraluz", (1,3,4), 450, 3, (.8,.91,1)),
    ]:
        bpy.ops.object.light_add(type='AREA', location=position)
        light = bpy.context.object
        light.name = name
        light.data.energy = power
        light.data.size = size
        light.data.color = color
        light.rotation_euler = (focus-light.location).to_track_quat('-Z','Y').to_euler()
    bpy.ops.object.select_all(action='DESELECT')
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == 'VIEW_3D':
                view = area.spaces.active
                view.region_3d.view_location = focus
                view.region_3d.view_rotation = camera.rotation_euler.to_quaternion()
                view.region_3d.view_distance = 3.8
                view.region_3d.view_perspective = 'ORTHO'
                view.overlay.show_extras = False
                view.shading.color_type = 'MATERIAL'
    scene.render.filepath = f"//{character}.png"
    bpy.ops.wm.save_as_mainfile(filepath=str(directory / f"{character}.blend"))
    bpy.ops.render.render(write_still=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("character", choices=["victor", "severino"])
    parser.add_argument("directory", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = 24
    bpy.context.scene.frame_end = 62
    {"victor": victor, "severino": severino}[args.character]()
    bpy.context.scene.frame_set(1)
    bpy.ops.export_scene.gltf(
        filepath=str(args.directory / f"{args.character}.glb"),
        export_format="GLB", export_animations=True,
        export_yup=True, export_cameras=False, export_lights=False,
    )
    studio(args.character, args.directory)


if __name__ == "__main__":
    main()
