"""Reconstituição em escala aproximada a partir do vídeo da sala."""

import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True
from gerar_personagens import ellipsoid, line, material, mesh, rounded_box, segment, text_label


def make_room():
    white = material("Parede branca", (.78,.80,.80), .83)
    skirting = material("Rodapé cinza", (.46,.49,.49), .58)
    grout = material("Rejunte", (.31,.32,.32), .82)
    tiles = [material(f"Cerâmica {i}", (.58+i*.018,.60+i*.017,.60+i*.016), .38) for i in range(4)]
    maple = material("Laminado claro", (.55,.385,.205), .5)
    oak = material("Moldura de madeira", (.48,.276,.109), .49)
    desk_white = material("MDF branco", (.69,.71,.72), .43)
    silver = material("Alumínio", (.47,.52,.55), .35, .58)
    black = material("Grafite dos equipamentos", (.019,.023,.028), .44)
    rubber = material("Preto fosco", (.009,.011,.012), .76)
    fabric = material("Estofado de tela", (.039,.045,.052), .83)
    green = material("Estofado verde", (.02,.21,.115), .84)
    screen = material("Vidro escuro dos monitores", (.021,.03,.043), .25, .16)
    panel = material("Painel preto de parede", (.017,.019,.023), .67)
    chalk = material("Branco dos adesivos", (.93,.93,.88), .74)
    shade = material("Persiana cinza", (.59,.65,.67), .72)
    dusk = material("Vidro da janela", (.37,.51,.55), .32, emission=.11)
    blue = material("Azul das embalagens", (.025,.134,.42), .58)
    fuchsia = material("Faixa do calendário", (.49,.071,.29), .61)
    yellow = material("Amarelo do mural", (.90,.65,.035), .56)
    red = material("Vermelho do mural", (.64,.067,.094), .62)
    paper = material("Papel dos impressos", (.89,.89,.83), .83)
    cyan = material("LED de energia", (.02,.27,.55), emission=1.3)
    porcelain = material("Quadro branco", (.87,.89,.89), .27)

    def box(name, location, dimensions, mat, bevel=0):
        if bevel:
            return rounded_box(name, location, dimensions, bevel, mat)
        x,y,z = location
        a,b,c = (value/2 for value in dimensions)
        vertices = [(x+dx*a,y+dy*b,z+dz*c) for dx,dy,dz in
                    [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]]
        faces = [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
        obj = mesh(name, vertices, faces, mat)
        for face in obj.data.polygons:
            face.use_smooth = False
        return obj

    # Medidas estimadas do diorama, com passagem entre as mesas lado a lado.
    half_width, half_depth = 2.30, 2.04
    base_width, base_depth = 2 * (half_width + .08), 2 * (half_depth + .08)
    box("Base do piso", (0,0,-.11), (base_width,base_depth,.22), grout, .021)
    tile_width, tile_depth = base_width / 9, base_depth / 8
    for row in range(8):
        for col in range(9):
            box("Lajota", ((col-4)*tile_width,(row-3.5)*tile_depth,.006),
                (tile_width-.009,tile_depth-.009,.032),
                tiles[(row*5+col*3+row//2)%4])
    walls = {}
    for name in ("north","east","south","west"):
        group = bpy.data.objects.new(f"Cutaway_{name}", None)
        group.empty_display_type = 'PLAIN_AXES'
        group.empty_display_size = .12
        bpy.context.collection.objects.link(group)
        walls[name] = group

    def point(wall, u, z, offset):
        if wall == "north":
            return (u,half_depth-offset,z)
        if wall == "south":
            return (-u,-half_depth+offset,z)
        if wall == "east":
            return (half_width-offset,-u,z)
        return (-half_width+offset,u,z)

    def plate(wall, name, u, z, width, height, mat, offset=.015, thickness=.018, radius=0):
        size = (width, thickness, height) if wall in ("north","south") else (thickness,width,height)
        obj = box(name, point(wall,u,z,offset), size, mat, radius)
        obj.parent = walls[wall]
        return obj

    def stroke(wall, name, coords, mat, radius=.009, offset=.033, angular=False):
        obj = line(name, [point(wall,u,z,offset) for u,z in coords], radius, mat)
        obj.parent = walls[wall]
        if angular:
            for vertex in obj.data.splines[0].bezier_points:
                vertex.handle_left_type = vertex.handle_right_type = 'VECTOR'

    def label(wall, name, value, u, z, size, mat, offset=.041):
        text = text_label(name,value,point(wall,u,z,offset),size,mat)
        text.rotation_euler.z = {"north":0,"south":math.pi,"east":-math.pi/2,"west":math.pi/2}[wall]
        text.parent = walls[wall]

    def ellipse(wall, name, u, z, rx, rz, mat, offset=.04):
        size = (rx,.008,rz) if wall in ("north","south") else (.008,rx,rz)
        ellipsoid(name, point(wall,u,z,offset), size, mat).parent = walls[wall]

    for wall, name, span in (
        ("north","Painel binário",base_width), ("east","Quadro e calendário",2*half_depth),
        ("south","Porta, persiana e robô",base_width), ("west","Balões e prateleira",2*half_depth),
    ):
        if wall == "south":
            edge = base_width / 2
            plate(wall,"Parede à esquerda da porta",(-edge-1.63)/2,1.34,edge-1.63,2.68,white,-.04,.08)
            plate(wall,"Parede • Porta, persiana e robô",(edge-.77)/2,1.34,edge+.77,2.68,white,-.04,.08)
            plate(wall,"Verga da porta",-1.20,2.385,.86,.59,white,-.04,.08)
            plate(wall,"Rodapé ao lado da porta",(half_width-.75)/2,.071,half_width+.75,.12,
                  skirting,.012,.022)
        else:
            plate(wall,f"Parede • {name}",0,1.34,span,2.68,white,-.04,.08)
            plate(wall,"Rodapé",0,.071,span-.16,.12,skirting,.012,.022)

    plate("west","Prateleira branca",.76,2.11,1.53,.045,desk_white,.17,.34,.011)
    for j in range(6):
        u = .117+j*.255
        for i in range(2 if j != 2 else 1):
            z = 2.245+i*.245
            plate("west","Caixa de insumos",u,z,.239,.238,paper,.169,.282,.004)
            plate("west","Faixa azul da caixa",u,z+.041,.240,.049,blue,.313,.009)
            for k in range(3):
                plate("west","Impressão da embalagem",u-.018,z-.048+k*.022,.105,.006,skirting,.319,.004)
    label("west","Adesivo Up","Up!",.81,1.80,.19,black)
    ellipse("north","Adesivo lâmpada",-.94,1.79,.084,.095,yellow)
    stroke("north","Contorno do soquete",[(-.97,1.716),(-.94,1.665),(-.89,1.696),(-.90,1.725)],black)
    for i in range(7):
        angle = .3 + i*.46
        stroke("north","Raio da lâmpada",[(-.94+r*math.cos(angle),1.79+r*math.sin(angle)) for r in (.12,.155)],black,.006)

    plate("north","Moldura de alumínio",.50,1.42,1.36,2.40,skirting,.017,.045,.018)
    plate("north","Painel escuro",.50,1.42,1.29,2.32,panel,.044)
    for i in range(10):
        plate("north","Junção horizontal do painel",.50,.41+i*.22,1.27,.008,rubber,.058,.007)
    for i, (x,z) in enumerate([(.15,1.06),(.29,1.15),(.42,1.23),(.67,1.36),(.82,1.49),
                                (.75,1.60),(.58,1.72),(.47,1.85),(.56,1.97),(.76,2.05),(.92,2.14)]):
        label("north","Adesivo binário","01"[i%2],x,z,.11 if i in (4,5,6) else .077,chalk,.063)
    plate("north","Adesivo do notebook",.90,.77,.35,.23,paper,.060,.008)
    ellipse("north","Logotipo geométrico do adesivo",.90,.78,.062,.064,red,.068)
    stroke("north","Teclado desenhado",[(.72,.66),(.65,.58),(1.07,.58),(1.07,.66),(.72,.66)],
           chalk,.012,.063,angular=True)
    for row in range(3):
        for col in range(3):
            plate("north","Adesivo do cubo",.04+col*.050,2.29+row*.050,.047,.047,
                  [yellow,green,red,blue,paper][(row*3+col)%5],.061,.007)

    stroke("east","Avião de papel",[(u-1.12,z-.16) for u,z in
           [(-.12,1.67),(.27,1.78),(.03,1.49),(-.04,1.62),(-.12,1.67),(.27,1.78),(-.07,1.54),(-.04,1.62)]],
           black,angular=True)
    for j in range(9):
        u=-1.67+j*.061
        z=1.33-.12*math.sin(j*.55)
        stroke("east","Rastro do avião",[(u,z),(u+.033,z+.013)],skirting,.009)
    plate("east","Adesivo calendário",-.62,2.10,.49,.45,paper,.015,.019,.008)
    plate("east","Faixa do calendário",-.62,2.285,.49,.077,fuchsia,.033)
    for row in range(4):
        for col in range(6):
            u=-.80+col*.072
            z=1.983+row*.061
            plate("east","Célula do calendário",u,z,.053,.040,skirting,.03,.009)
            plate("east","Dia do calendário",u,z,.045,.032,paper,.037,.006)

    plate("east","Moldura do quadro branco",.79,1.72,1.55,1.08,oak,.024,.049,.012)
    plate("east","Quadro branco",.79,1.72,1.46,.985,porcelain,.056,.028)
    for u,z in [(.18,2.07),(.39,2.09),(1.20,2.10),(1.41,2.01),(1.41,1.81)]:
        plate("east","Folha fixada ao quadro",u,z,.16,.18,paper,.076,.005)
        for j in range(3):
            plate("east","Linha impressa",u,z+.042-j*.034,.108,.008,skirting,.081,.004)
    for u in (-1.64,-.76):
        plate("south","Batente vertical",u,1.045,.055,2.09,skirting,.008,.087,.007)
    plate("south","Batente superior",-1.20,2.097,.92,.042,skirting,.008,.087,.007)
    plate("south","Porta branca",-1.22,1.032,.796,2.04,desk_white,.026,.046,.011)
    plate("south","Espelho da fechadura",-.88,1.02,.041,.116,black,.057,.028,.007)
    segment("Maçaneta",point("south",-.84,1.04,.084),point("south",-.94,1.04,.084),.016,silver).parent = walls["south"]

    plate("south","Caixilho da janela",-.20,1.64,1.04,1.54,desk_white,.028,.058)
    plate("south","Vidro por trás da persiana",-.20,1.64,.98,1.44,dusk,.062,.021)
    plate("south","Trilho da persiana",-.20,2.39,1.04,.06,desk_white,.11,.075)
    for i in range(12):
        u=-.649+i*.082
        slat = plate("south","Lâmina vertical",u,1.64,.069,1.43,shade,.125,.022,.005)
        slat.rotation_euler.z = .16
    plate("south","Ar-condicionado",.99,2.46,.96,.24,desk_white,.13,.22,.046)
    plate("south","Painel frontal do ar",.99,2.496,.84,.124,skirting,.245,.027,.013)
    plate("south","Saída de ar",.99,2.39,.84,.065,black,.248,.018,.007)
    for j in range(3):
        plate("south","Aleta do ar",.99,2.37+j*.017,.81,.004,skirting,.260,.007)
    for u,z,w,h,sign in [(-1.05,2.10,1.20,.45,-1),(-.90,1.64,1.10,.40,1)]:
        plate("west","Balão preto do mural",u,z,w,h,panel,.024,.028,.014)
        stroke("west","Ponta do balão",[(u+sign*w*.39,z-h*.42),(u+sign*w*.48,z-h*.68),
                                      (u+sign*w*.33,z-h*.46)],black,.015)
    stroke("south","Tronco do robô do mural",[(.76,2.20),(1.18,2.20),(1.28,1.34),
           (1.10,1.19),(.81,1.21),(.68,1.37),(.76,2.20)],black,.018)
    stroke("south","Placa do abdômen",[(.83,1.49),(.78,1.63),(.87,1.73),(1.10,1.71),
           (1.19,1.56),(1.12,1.46),(.83,1.49)],black,.013)
    for u in (.67,1.28):
        ellipse("south","Ombro amarelo do mural",u,2.13,.10,.059,yellow)
        outer = u+(.10 if u>1 else -.10)
        stroke("south","Braço desenhado",[(u,2.10),(outer,1.68),(outer,1.49),(outer+.04,1.40)],black,.016)
    for i in range(3):
        r=.077+i*.052
        stroke("south","Arco Wi-Fi do robô",[(.98+r*math.cos(a),1.82+r*math.sin(a)) for a in
               (.48+j*.14 for j in range(17))],yellow,.018)
    ellipse("south","Ponto do Wi-Fi",.98,1.84,.025,.025,yellow)

    def workstation(x,y,angle,top,portraits=(),laptop=False):
        c,s = math.cos(angle),math.sin(angle)
        def at(a,b,z):
            return (x+a*c-b*s,y+a*s+b*c,z)
        def part(name,a,b,z,dims,mat,bevel=0):
            obj=box(name,at(a,b,z),dims,mat,bevel)
            # Cubos simples têm vértices em coordenadas globais, ao contrário dos chanfrados.
            if not bevel:
                origin=Vector(at(a,b,z))
                for vertex in obj.data.vertices:
                    px,py,_=vertex.co-origin
                    vertex.co.x=origin.x+px*c-py*s
                    vertex.co.y=origin.y+px*s+py*c
            else:
                obj.rotation_euler.z=angle
            return obj
        part("Tampo de estação",0,0,.79,(1.51,.72,.063),top,.022)
        part("Gaveteiro",.49,.03,.38,(.43,.58,.72),top,.020)
        part("Suporte lateral",-.675,0,.38,(.047,.68,.73),top,.009)
        for i in range(3):
            part("Divisão de gaveta",.49,-.269,.23+i*.19,(.405,.008,.008),skirting)
            part("Puxador",.49,-.288,.32+i*.19,(.12,.032,.026),silver,.007)
        for a in (-.36,.34):
            part("Base de monitor",a,.145,.845,(.24,.18,.041),black,.011)
            part("Coluna do monitor",a,.19,.99,(.055,.056,.30),silver,.008)
            portrait = a in portraits
            w,h = (.32,.52) if portrait else (.54,.333)
            center = 1.07+h/2
            part("Monitor vertical" if portrait else "Monitor",a,.19,center,(w,.065,h),black,.014)
            part("Tela",a,.151,center+.005,(w-.039,.013,h-.046),screen,.004)
            part("LED do monitor",a+w/2-.035,.142,1.087,(.028,.011,.008),cyan)
        if laptop:
            part("Base do notebook",.0,.014,.836,(.306,.218,.018),black,.005)
            part("Teclado do notebook",.0,.022,.847,(.266,.132,.004),fabric)
            display = part("Tampa do notebook",.0,.148,.944,(.302,.018,.201),black,.007)
            display.rotation_euler.x = -.16
            display = part("Tela do notebook",.0,.135,.944,(.282,.008,.181),screen,.004)
            display.rotation_euler.x = -.16
        part("Teclado",-.08,-.141,.841,(.44,.159,.023),rubber,.008)
        for row in range(4):
            for col in range(12):
                part("Tecla",-.269+col*.034,-.192+row*.031,.857,(.025,.023,.009),fabric)
        part("Mouse pad",.35,-.17,.828,(.273,.22,.006),fabric,.003)
        ellipsoid("Mouse",at(.34,-.16,.858),(.044,.068,.024),black)
        part("Torre de computador",-.49,.11,.281,(.202,.416,.466),black,.015)
        for z in (.208,.259,.313,.368):
            part("Ventilação da torre",-.49,-.104,z,(.159,.014,.013),rubber)
        part("LED da torre",-.52,-.105,.471,(.020,.016,.012),cyan)
        for j in range(3):
            line("Cabo da estação",[at(-.40,.24,.97-j*.037),at(-.60,.28,.87-j*.018),
                 at(-.66,.22,.66-j*.019),at(-.54,.18,.43)],.006,rubber)

    def chair(x,y,angle,seat_mat,headrest=False,back_mat=None):
        c,s=math.cos(angle),math.sin(angle)
        def at(a,b,z): return (x+a*c-b*s,y+a*s+b*c,z)
        def pad(name,a,b,z,dims,mat,radius):
            obj=box(name,at(a,b,z),dims,mat,radius)
            obj.rotation_euler.z=angle
        segment("Coluna da cadeira",at(0,0,.105),at(0,0,.49),.031,silver)
        for i in range(5):
            t=math.tau*i/5
            a,b=.28*math.sin(t),.28*math.cos(t)
            segment("Raio da base",at(0,0,.117),at(a,b,.066),.021,black)
            ellipsoid("Rodízio",at(a,b,.048),(.035,.031,.037),rubber)
        pad("Assento",0,0,.50,(.47,.43,.086),seat_mat,.039)
        pad("Moldura do encosto",0,-.206,.78,(.45,.077,.45),black,.037)
        pad("Tela do encosto",0,-.164,.78,(.37,.028,.368),back_mat or seat_mat,.012)
        for side in (-1,1):
            pad("Haste do braço",side*.232,-.05,.58,(.032,.039,.18),black,.012)
            pad("Apoio de braço",side*.235,-.014,.674,(.063,.255,.035),black,.013)
        if headrest:
            pad("Haste do apoio de cabeça",0,-.217,1.022,(.060,.044,.115),black,.013)
            pad("Apoio de cabeça",0,-.216,1.11,(.307,.070,.144),back_mat or fabric,.027)

    cover = material("Capa vermelha da cadeira", (.49,.032,.048), .84)
    # Os tampos de 1,51 m deixam 0,63 m livres entre as pontas.
    workstation(-1.07,1.03,math.pi,maple,(-.36,),True)
    chair(-1.07,1.67,math.pi,fabric,True,cover)
    workstation(1.07,1.03,math.pi,maple,(-.36,))
    chair(1.07,1.67,math.pi,fabric)
    workstation(-.64,-1.59,math.pi,desk_white,(.34,),True)
    chair(-.65,-.91,math.pi,fabric)
    chair(1.49,.17,0,green)

    box("Apoio da impressora", (-2.01,-.31,.34), (.41,.43,.66), maple,.014)
    box("Impressora branca", (-2.01,-.31,.789), (.42,.37,.222), desk_white,.027)
    box("Bandeja escura da impressora", (-2.01,-.31,.905), (.34,.242,.021), black,.013)
    box("Saída de papel da impressora", (-1.795,-.31,.798), (.014,.27,.046), black,.006)
    box("Caixa junto ao quadro", (2.02,-.71,.307), (.40,.37,.606), maple,.006)
    box("Etiqueta da caixa", (2.02,-.71,.613), (.23,.12,.005), paper)

    monitor_shelf = [
        box("Prateleira sob o quadro", (2.13,-.40,.99), (.36,.68,.057), desk_white,.018),
        box("Monitor de apoio", (2.14,-.40,1.245), (.077,.515,.321), black,.018),
        box("Tela do monitor de apoio", (2.097,-.40,1.245), (.015,.474,.275), screen,.006),
        box("Base do monitor de apoio", (2.14,-.40,1.042), (.225,.257,.041), black,.012),
    ]
    for obj in monitor_shelf:
        obj.parent = walls["east"]
    return walls


def main():
    target = Path(sys.argv[sys.argv.index("--")+1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    walls = make_room()
    bpy.ops.export_scene.gltf(filepath=str(target/"sala-ti.glb"), export_format="GLB",
                               export_animations=False, export_cameras=False, export_lights=False)
    scene = bpy.context.scene
    scene.world = bpy.data.worlds.new("Ambiente")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs["Color"].default_value = (.28,.33,.41,1)
    scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = .45
    focus = Vector((0,.07,1.02))
    bpy.ops.object.camera_add(location=(.45,-7.25,6.15))
    camera = bpy.context.object
    camera.rotation_euler = (focus-camera.location).to_track_quat('-Z','Y').to_euler()
    camera.data.lens = 37
    scene.camera = camera
    for name, position, energy, size in [
        ("Painel de luz principal", (0,-2.8,6.2), 820, 5.4),
        ("Preenchimento", (-3,3,5.1), 440, 4.4),
        ("Luz da janela", (-4,-2,3.4), 350, 3.2),
    ]:
        bpy.ops.object.light_add(type='AREA', location=position)
        light=bpy.context.object
        light.name=name
        light.rotation_euler=(focus-light.location).to_track_quat('-Z','Y').to_euler()
        light.data.energy=energy
        light.data.size=size
    bpy.ops.object.select_all(action='DESELECT')
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == 'VIEW_3D':
                view = area.spaces.active
                view.region_3d.view_location = focus
                view.region_3d.view_rotation = camera.rotation_euler.to_quaternion()
                view.region_3d.view_distance = 10
                view.region_3d.view_perspective = 'ORTHO'
                view.overlay.show_extras = False
                view.shading.color_type = 'MATERIAL'
    scene.render.engine='CYCLES'
    scene.cycles.samples=32
    scene.cycles.use_denoising=True
    scene.render.film_transparent=True
    scene.render.resolution_x=900
    scene.render.resolution_y=720
    scene.render.resolution_percentage=100
    scene.render.filepath="//sala-ti.png"
    bpy.ops.wm.save_as_mainfile(filepath=str(target/"sala-ti.blend"))
    for obj in walls["south"].children_recursive:
        obj.hide_render = True
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
