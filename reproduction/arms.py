"""Blender 4.3.2. Orthographic model views from the logged initial configurations.
blender -b --factory-startup -t 6 --python arms.py
"""
import bpy,json,os,math
from mathutils import Vector,Matrix,Quaternion
import xml.etree.ElementTree as ET
from pathlib import Path
C=json.load(open('data/coefficients.json'))
xml=ET.parse('model/iiwas/iiwa1.xml')
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.engine='CYCLES'
sc.cycles.samples=36
sc.cycles.use_denoising=False
sc.render.resolution_x=760
sc.render.resolution_y=740
sc.render.resolution_percentage=100
sc.render.film_transparent=True
sc.world=bpy.data.worlds.new('Studio')
sc.world.use_nodes=True
sc.world.node_tree.nodes["Background"].inputs[0].default_value=(.92,.92,.92,1)
sc.world.node_tree.nodes["Background"].inputs[1].default_value=.5
sc.view_settings.view_transform='AgX'
sc.view_settings.look='AgX - Medium High Contrast'
def mat(n,col,metal):
 m=bpy.data.materials.new(n);m.use_nodes=True
 b=m.node_tree.nodes.get('Principled BSDF')
 b.inputs['Base Color'].default_value=(*col,1)
 b.inputs['Roughness'].default_value=.61
 b.inputs['Metallic'].default_value=metal
 return m
casing=mat('Arm',(.155,.166,.18),.25)
metal=mat('Steel',(.21,.245,.28),.53)
graphite=mat('Mallet',(.025,.035,.045),.1)
desk=mat('Table',(.72,.72,.72),.05)
meshes={}
for mesh in xml.findall('asset/mesh'):
 name=mesh.get('name')
 bpy.ops.wm.stl_import(filepath=os.path.abspath('model/iiwas/assets/'+mesh.get('file')))
 obj=bpy.context.object
 obj.data.materials.append(graphite if name=='EE_mallet_foam' else (metal if name in ['link_7','link_0','EE_arm'] else casing))
 if name.startswith('link_'):
    for face in obj.data.polygons:face.use_smooth=True
 meshes[name]=obj
def cylinder(rad,height,loc,mt):
 bpy.ops.mesh.primitive_cylinder_add(radius=rad,depth=height,vertices=96,location=loc)
 o=bpy.context.object;o.data.materials.append(mt)
 mod=o.modifiers.new('Rim','BEVEL');mod.width=.001;mod.segments=3
 return o
def cube(pos,size,mt):
 bpy.ops.mesh.primitive_cube_add(size=1,location=pos)
 o=bpy.context.object;o.dimensions=size;o.data.materials.append(mt)
 return o
def v(s):return [float(x) for x in s.split()]
def pose(node,parent):
 global idx
 a=parent@Matrix.Translation(Vector(v(node.get('pos','0 0 0'))))@Quaternion(v(node.get('quat','1 0 0 0'))).normalized().to_matrix().to_4x4()
 for joint in node.findall('joint'):
    if idx in [1,3,5,7]:assert (a.translation-Vector(row['anchors'][idx//2])).length<1e-5
    a=a@Matrix.Rotation(row['q'][idx],4,Vector(v(joint.get('axis'))))
    idx+=1
 for geom in node.findall('geom'):
    name=geom.get('mesh')
    if name:meshes[name].matrix_world=a@Matrix.Translation(Vector(v(geom.get('pos','0 0 0'))))
 for child in node.findall('body'):pose(child,a)
cube((-0.855,0,-.041),(.26,.65,.051),desk)
cube((-.855,-.326,-.040),(.26,.006,.044),metal)
cube((-1.51,0,-.112),(.28,.28,.024),metal)
target=Vector((-1.205,0,.354))
def aim(o):o.rotation_euler=(target-o.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add(location=target+Vector((.12,-4,.32)))
cam=bpy.context.object;cam.data.type='ORTHO';cam.data.ortho_scale=1.008;aim(cam);sc.camera=cam
for pos,w,size in [((-3.25,-2,3.8),175,2.4),((1,-1.7,1.9),70,2.5),((-1,1.6,2.1),155,1.8)]:
 bpy.ops.object.light_add(type='AREA',location=pos)
 l=bpy.context.object;l.data.shape='DISK';l.data.size=size;l.data.energy=w;aim(l)
for mm in [0,40,200,360]:
 row=C[str(mm)];idx=0
 pose(xml.find('worldbody/body'),Matrix.Identity(4))
 sc.render.filepath=os.path.abspath('report/fig/arm%d.png'%mm)
 bpy.ops.render.render(write_still=True)
