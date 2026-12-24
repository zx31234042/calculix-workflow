# PrePoMax session journal
# The PrePoMax object is available as 'pmx'.
#
# Generated 2026-12-24 16:33:11 by PrePoMax v3.0.0
# Opened from: C:\Users\zx312\prepomax_test\shell_endcap_0p25.pmx
# 65 commands, 0 not emitted
#
#   PrePoMax.com --script journal_37d329b4a220426fafad18b2998f2169.py -g No -x Yes -w <work directory>
#
# The files the session saved or exported are written to the work directory of the
# replay, pmx.work_directory, under their names, and read back from there. Two files
# of the same name get numbered names, name_2.ext. The replay never overwrites a file
# it did not write itself: one already in the work directory stops it with
# FileExistsError, so replay in an empty one. A replay recorded as a script and run
# again - Regenerate, Undo, Redo - finds the files of its first run there and
# writes over them, which pmx.is_rerun tells it.

import os

_journal_outputs = set()


def _output(name):
    path = os.path.join(pmx.work_directory, name)
    key = os.path.normcase(os.path.abspath(path))
    if not pmx.is_rerun and key not in _journal_outputs and os.path.exists(path):
        raise FileExistsError(path + ' exists and was not written by this ' +
                              'replay; replay in an empty work directory')
    _journal_outputs.add(key)
    return path


# New model - the journal starts from an empty model
pmx.model.properties.unit_system = 'MM_TON_S_C'
pmx.model.properties.model_space = 'ThreeD'
pmx.import_file(r'D:\work\20261021 磁学耐压壳体\temp\FEA用模型\03-01\磁场传感器筒体+端盖-0.25.STEP')
pmx.import_file(r'C:\Users\zx312\prepomax_test\shell_endcap_0p25.step')
pmx.model.mesh.generate(['Solid_part-1'])
pmx.model.mesh.generate(['Solid_part-3', 'Solid_part-2', 'Solid_part-1'])
pmx.save(_output('shell_endcap_0p25.pmx'))
pmx.model.materials.add('Al2O3_ceramic', [pmx.create.elastic(370000.0, 0.22)])
selection_1 = pmx.create.selection_by_pick(
    'femodel', 'parts',
    [-5.1444029029747753, 40.794771928071121, 50.4615586298905], 'GeometryPart',
    direction=[0.0, 0.0, -1.0], part_ids=[2], precision=5.9189060635839041)
selection_1.add_by_area(
    [[147.90159606933594, 28.272209167480469, 99.14599609375, -1.0, 0.0, 0.0],
     [148.74716186523438, 29.117767333984375, -51.868991851806641, 1.0, 0.0,
      0.0],
     [148.74716186523438, 28.272209167480469, -51.868991851806641, 0.0, -1.0,
      0.0],
     [147.90159606933594, 29.117767333984375, 99.14599609375, 0.0, 1.0, 0.0],
     [148.74716186523438, 29.117767333984375, 99.14599609375, 0.0, 0.0, 1.0],
     [147.90159606933594, 28.272209167480469, -51.868991851806641, 0.0, 0.0,
      -1.0]],
    'GeometryPart', part_ids=[1], operation='Add')
selection_1.add_by_area(
    [[342.37994384765625, 35.036674499511719, 99.14599609375, -1.0, 0.0, 0.0],
     [343.22549438476563, 35.882232666015625, -51.868991851806641, 1.0, 0.0,
      0.0],
     [343.22549438476563, 35.036674499511719, -51.868991851806641, 0.0, -1.0,
      0.0],
     [342.37994384765625, 35.882232666015625, 99.14599609375, 0.0, 1.0, 0.0],
     [343.22549438476563, 35.882232666015625, 99.14599609375, 0.0, 0.0, 1.0],
     [342.37994384765625, 35.036674499511719, -51.868991851806641, 0.0, 0.0,
      -1.0]],
    'GeometryPart', part_ids=[3], operation='Add')
selection_1.add_by_area(
    [[342.37994384765625, 35.036674499511719, 99.14599609375, -1.0, 0.0, 0.0],
     [343.22549438476563, 35.882232666015625, -51.868991851806641, 1.0, 0.0,
      0.0],
     [343.22549438476563, 35.036674499511719, -51.868991851806641, 0.0, -1.0,
      0.0],
     [342.37994384765625, 35.882232666015625, 99.14599609375, 0.0, 1.0, 0.0],
     [343.22549438476563, 35.882232666015625, 99.14599609375, 0.0, 0.0, 1.0],
     [342.37994384765625, 35.036674499511719, -51.868991851806641, 0.0, 0.0,
      -1.0]],
    'GeometryPart', part_ids=[1], operation='Add')
pmx.model.sections.add_solid('Solid_Section-1', 'Al2O3_ceramic', selection_1)
pmx.save(_output('shell_endcap_0p25.pmx'))
pmx.model.steps.add_static(
    'Step-1', nlgeom=False, incrementation_type='Default',
    solver_type='Pardiso', output_frequency=float('nan'), perturbation=False,
    run_analysis=True, copy_bcs_and_loads=True)
pmx.jobs.add('Analysis-1')
pmx.jobs.replace(
    'Analysis-1', 'shell_endcap_0p25', fem_solver='Calculix',
    argument='shell_endcap_0p25', compatibility_mode=False,
    inherit_executable=True, inherit_work_directory=True,
    inherit_number_of_cpus=True, inherit_environment_variables=True)
pmx.save(_output('shell_endcap_0p25.pmx'))
selection_2 = pmx.create.selection_by_pick(
    'femodel', 'geometry',
    [-6.8355189211416132, 40.794771928071121, 50.4615586298905], 'Geometry',
    direction=[0.0, 0.0, -1.0], part_ids=[2], precision=5.9189060635839041)
pmx.model.steps['Step-1'].bcs.add_fixed('Fixed-1', selection_2)
pmx.save(_output('shell_endcap_0p25.pmx'))
selection_3 = pmx.create.selection_by_pick(
    'femodel', 'surfaces',
    [147.90159674112275, 28.130631041636789, 37.578642500052588], 'Geometry',
    direction=[0.0, 0.0, -1.0], part_ids=[1], precision=5.9189060635839041)
selection_3.configure(limit_to='FirstGeometryType')
pmx.model.steps['Step-1'].loads.add_pressure(
    'Pressure-1', selection_3, 15.23, distribution_name='Constant',
    amplitude_name='Default')
pmx.save(_output('shell_endcap_0p25.pmx'))
selection_4 = pmx.create.selection_by_pick(
    'femodel', 'surfaces', [342.5, 2.26985332451375, 40.418483122935626],
    'GeometrySurface', direction=[0.0, 0.0, 0.0], part_ids=[1],
    part_offsets=[[1, 0.0, 0.0, 0.0]])
selection_4.add_by_pick(
    [298.04545454545371, 2.2392895220662, 39.874244197864996],
    'GeometrySurface', direction=[0.0, 0.0, 0.0], part_ids=[1], operation='Add',
    part_offsets=[[1, 0.0, 0.0, 0.0]])
selection_4.add_by_pick(
    [344.0, 2.802327756859925, 49.900068838077623], 'GeometrySurface',
    direction=[0.0, 0.0, 0.0], part_ids=[1], operation='Add',
    part_offsets=[[1, 0.0, 0.0, 0.0]])
selection_4.configure(enable_shell_edge_faces=True)
selection_5 = pmx.create.selection_by_pick(
    'femodel', 'surfaces', [338.55, 2.4107336051064623, 39.854177481961],
    'GeometrySurface', direction=[0.0, 0.0, 0.0], part_ids=[3],
    part_offsets=[[3, 0.0, 0.0, 0.0]])
selection_5.add_by_pick(
    [299.34999999999997, 2.3811201645750879, 39.364608948843376],
    'GeometrySurface', direction=[0.0, 0.0, 0.0], part_ids=[3], operation='Add',
    part_offsets=[[3, 0.0, 0.0, 0.0]])
selection_5.add_by_pick(
    [302.525, 2.4107336051064623, 39.854177481961], 'GeometrySurface',
    direction=[0.0, 0.0, 0.0], part_ids=[3], operation='Add',
    part_offsets=[[3, 0.0, 0.0, 0.0]])
selection_5.add_by_pick(
    [318.82500000000005, 2.4107336051064623, 39.854177481961],
    'GeometrySurface', direction=[0.0, 0.0, 0.0], part_ids=[3], operation='Add',
    part_offsets=[[3, 0.0, 0.0, 0.0]])
selection_5.add_by_pick(
    [344.0, 3.4654295573405505, 57.290380130319], 'GeometrySurface',
    direction=[0.0, 0.0, 0.0], part_ids=[3], operation='Add',
    part_offsets=[[3, 0.0, 0.0, 0.0]])
selection_5.configure(enable_shell_edge_faces=True)
pmx.model.constraints.add_tie(
    'Solid_part-1_to_Solid_part-3', selection_4, selection_5,
    position_tolerance=0.01, adjust=False)
selection_6 = pmx.create.selection_by_pick(
    'femodel', 'surfaces',
    [1.5000000000001, 2.2698533245137629, 40.418483122935626],
    'GeometrySurface', direction=[0.0, 0.0, 0.0], part_ids=[1],
    part_offsets=[[1, 0.0, 0.0, 0.0]])
selection_6.add_by_pick(
    [45.954545454545368, 2.2392895220661626, 39.874244197864996],
    'GeometrySurface', direction=[0.0, 0.0, 0.0], part_ids=[1], operation='Add',
    part_offsets=[[1, 0.0, 0.0, 0.0]])
selection_6.add_by_pick(
    [0.0, 2.8023277568599747, 49.90006883807763], 'GeometrySurface',
    direction=[0.0, 0.0, 0.0], part_ids=[1], operation='Add',
    part_offsets=[[1, 0.0, 0.0, 0.0]])
selection_6.configure(enable_shell_edge_faces=True)
selection_7 = pmx.create.selection_by_pick(
    'femodel', 'surfaces', [5.45, 39.854177481961, 2.4107336051064623],
    'GeometrySurface', direction=[0.0, 0.0, 0.0], part_ids=[2],
    part_offsets=[[2, 0.0, 0.0, 0.0]])
selection_7.add_by_pick(
    [44.65, 39.364608948843376, 2.3811201645750879], 'GeometrySurface',
    direction=[0.0, 0.0, 0.0], part_ids=[2], operation='Add',
    part_offsets=[[2, 0.0, 0.0, 0.0]])
selection_7.add_by_pick(
    [41.474999999999994, 39.854177481961, 2.4107336051064623],
    'GeometrySurface', direction=[0.0, 0.0, 0.0], part_ids=[2], operation='Add',
    part_offsets=[[2, 0.0, 0.0, 0.0]])
selection_7.add_by_pick(
    [25.175, 39.854177481961, 2.4107336051064623], 'GeometrySurface',
    direction=[0.0, 0.0, 0.0], part_ids=[2], operation='Add',
    part_offsets=[[2, 0.0, 0.0, 0.0]])
selection_7.add_by_pick(
    [1.5057399771478624E-15, 57.290380130319, 3.4654295573405505],
    'GeometrySurface', direction=[0.0, 0.0, 0.0], part_ids=[2], operation='Add',
    part_offsets=[[2, 0.0, 0.0, 0.0]])
selection_7.configure(enable_shell_edge_faces=True)
pmx.model.constraints.add_tie(
    'Solid_part-1_to_Solid_part-2', selection_6, selection_7,
    position_tolerance=0.01, adjust=False)
pmx.save(_output('shell_endcap_0p25.pmx'))
pmx.jobs['shell_endcap_0p25'].run(wait=True)
pmx.jobs.open_results('shell_endcap_0p25')
pmx.model.steps['Step-1'].bcs.remove(['Fixed-1'])
selection_8 = pmx.create.selection_by_pick(
    'femodel', 'geometry', [354.0, 34.322918536784847, 41.734228605407843],
    'Geometry', direction=[-1.0, 0.0, 0.0], part_ids=[3],
    precision=6.106243477497685)
pmx.model.steps['Step-1'].bcs.add_fixed('Fixed-1', selection_8)
pmx.save(_output('shell_endcap_0p25.pmx'))
pmx.jobs['shell_endcap_0p25'].run(wait=True)
pmx.jobs.open_results('shell_endcap_0p25')
selection_9 = pmx.create.selection_by_pick(
    'femodel', 'geometry',
    [147.14012760741608, 34.01509305009229, 32.3599974216995], 'Geometry',
    direction=[0.0, -1.0, 0.0], part_ids=[1], precision=6.1059335470330325)
pmx.model.steps['Step-1'].bcs.add_displacement_rotation(
    'Displacement_Rotation-1', selection_9, fixed_dofs=['U2'],
    amplitude_name='Default', coordinate_system_name='Global')
selection_10 = pmx.create.selection_by_pick(
    'femodel', 'geometry',
    [147.13684458767304, 28.104153206620872, 37.597429530271555], 'Geometry',
    direction=[0.0, 0.0, -1.0], part_ids=[1], precision=6.1067399258347166)
pmx.model.steps['Step-1'].bcs.add_displacement_rotation(
    'Displacement_Rotation-2', selection_10, fixed_dofs=['U3'],
    amplitude_name='Default', coordinate_system_name='Global')
pmx.save(_output('shell_endcap_0p25.pmx'))
pmx.jobs['shell_endcap_0p25'].run(wait=True)
pmx.save(_output('shell_endcap_0p25.pmx'))
pmx.model.steps['Step-1'].bcs.remove(
    ['Displacement_Rotation-2', 'Displacement_Rotation-1'])
selection_11 = pmx.create.selection_by_pick(
    'femodel', 'geometry',
    [147.1354364164977, 32.534436508597445, 21.436750499615481], 'Geometry',
    direction=[0.0, 1.0, 0.0], part_ids=[1], precision=6.1070857924391646)
pmx.model.steps['Step-1'].bcs.add_displacement_rotation(
    'Displacement_Rotation-1', selection_11, fixed_dofs=['U2'],
    amplitude_name='Default', coordinate_system_name='Global')
pmx.save(_output('shell_endcap_0p25.pmx'))
pmx.jobs['shell_endcap_0p25'].run(wait=True)
pmx.model.steps['Step-1'].bcs.remove(['Displacement_Rotation-1'])
pmx.save(_output('shell_endcap_0p25.pmx'))
selection_12 = pmx.create.selection_by_pick(
    'geometry', 'parts',
    [147.1354364164977, 32.5480106678974, 21.407421610371227], 'GeometryPart',
    direction=[0.0, 1.0, 0.0], part_ids=[1], precision=6.1070857924391646)
selection_12.add_by_area(
    [[5.8000221252441406, -34.14599609375, 21.290660858154297, -1.0, 0.0, 0.0],
     [6.6724634170532227, 116.86899566650391, 22.163101196289063, 1.0, 0.0,
      0.0],
     [6.6724634170532227, 116.86899566650391, 21.290660858154297, 0.0, 0.0,
      -1.0],
     [5.8000221252441406, -34.14599609375, 22.163101196289063, 0.0, 0.0, 1.0],
     [6.6724634170532227, -34.14599609375, 22.163101196289063, 0.0, -1.0, 0.0],
     [5.8000221252441406, 116.86899566650391, 21.290660858154297, 0.0, 1.0,
      0.0]],
    'GeometryPart', part_ids=[1], operation='Add')
selection_12.add_by_area(
    [[5.8000221252441406, -34.14599609375, 21.290660858154297, -1.0, 0.0, 0.0],
     [6.6724634170532227, 116.86899566650391, 22.163101196289063, 1.0, 0.0,
      0.0],
     [6.6724634170532227, 116.86899566650391, 21.290660858154297, 0.0, 0.0,
      -1.0],
     [5.8000221252441406, -34.14599609375, 22.163101196289063, 0.0, 0.0, 1.0],
     [6.6724634170532227, -34.14599609375, 22.163101196289063, 0.0, -1.0, 0.0],
     [5.8000221252441406, 116.86899566650391, 21.290660858154297, 0.0, 1.0,
      0.0]],
    'GeometryPart', part_ids=[2], operation='Add')
selection_12.add_by_area(
    [[328.60311889648438, -34.14599609375, 21.290660858154297, -1.0, 0.0, 0.0],
     [329.47555541992188, 116.86899566650391, 22.163101196289063, 1.0, 0.0,
      0.0],
     [329.47555541992188, 116.86899566650391, 21.290660858154297, 0.0, 0.0,
      -1.0],
     [328.60311889648438, -34.14599609375, 22.163101196289063, 0.0, 0.0, 1.0],
     [329.47555541992188, -34.14599609375, 22.163101196289063, 0.0, -1.0, 0.0],
     [328.60311889648438, 116.86899566650391, 21.290660858154297, 0.0, 1.0,
      0.0]],
    'GeometryPart', part_ids=[1], operation='Add')
selection_12.add_by_area(
    [[328.60311889648438, -34.14599609375, 21.290660858154297, -1.0, 0.0, 0.0],
     [329.47555541992188, 116.86899566650391, 22.163101196289063, 1.0, 0.0,
      0.0],
     [329.47555541992188, 116.86899566650391, 21.290660858154297, 0.0, 0.0,
      -1.0],
     [328.60311889648438, -34.14599609375, 22.163101196289063, 0.0, 0.0, 1.0],
     [329.47555541992188, -34.14599609375, 22.163101196289063, 0.0, -1.0, 0.0],
     [328.60311889648438, 116.86899566650391, 21.290660858154297, 0.0, 1.0,
      0.0]],
    'GeometryPart', part_ids=[3], operation='Add')
selection_12.configure(limit_to='FirstMesherType')
pmx.model.mesh.setup_items.add_meshing_parameters(
    'Meshing_Parameters-1', selection_12, max_size=9.6, min_size=0.19,
    grading=0.3, elements_per_edge=2.0, elements_per_curve=2.0,
    second_order=True, midside_nodes_on_geometry=False, relative_size=False,
    split_compound_mesh=False, merge_compound_parts=False, merge_cells=True)
pmx.model.mesh.generate(['Solid_part-3', 'Solid_part-1'])
pmx.model.mesh.generate(['Solid_part-3', 'Solid_part-2', 'Solid_part-1'])
pmx.save(_output('shell_endcap_0p25.pmx'))
pmx.jobs['shell_endcap_0p25'].run(wait=True)
pmx.model.mesh.generate(['Solid_part-3', 'Solid_part-1'])
pmx.model.mesh.generate(['Solid_part-3', 'Solid_part-2', 'Solid_part-1'])
pmx.model.mesh.setup_items.replace_meshing_parameters(
    'Meshing_Parameters-1', 'Meshing_Parameters-1', selection_12, max_size=4.0,
    min_size=0.19, grading=0.3, elements_per_edge=2.0, elements_per_curve=2.0,
    second_order=True, midside_nodes_on_geometry=False, relative_size=False,
    split_compound_mesh=False, merge_compound_parts=False, merge_cells=True)
pmx.model.mesh.generate(['Solid_part-3', 'Solid_part-2', 'Solid_part-1'])
pmx.save(_output('shell_endcap_0p25.pmx'))
pmx.jobs['shell_endcap_0p25'].run(wait=True)
pmx.model.mesh.setup_items.replace_meshing_parameters(
    'Meshing_Parameters-1', 'Meshing_Parameters-1', selection_12, max_size=3.0,
    min_size=0.19, grading=0.3, elements_per_edge=2.0, elements_per_curve=2.0,
    second_order=True, midside_nodes_on_geometry=False, relative_size=False,
    split_compound_mesh=False, merge_compound_parts=False, merge_cells=True)
pmx.model.mesh.generate(['Solid_part-3', 'Solid_part-2', 'Solid_part-1'])
pmx.save(_output('shell_endcap_0p25.pmx'))
pmx.jobs['shell_endcap_0p25'].run(wait=True)
selection_13 = pmx.create.selection_by_pick(
    'femodel', 'surfaces', [341.75, 1.170832698334525, 40.238909923613747],
    'GeometrySurface', direction=[0.0, 0.0, 0.0], part_ids=[1],
    part_offsets=[[1, 0.0, 0.0, 0.0]])
selection_13.add_by_pick(
    [326.44117647058624, 1.1628965782095873, 39.966163165425371],
    'GeometrySurface', direction=[0.0, 0.0, 0.0], part_ids=[1], operation='Add',
    part_offsets=[[1, 0.0, 0.0, 0.0]])
selection_13.add_by_pick(
    [344.0, 1.7738626261103498, 60.963704319543119], 'GeometrySurface',
    direction=[0.0, 0.0, 0.0], part_ids=[1], operation='Add',
    part_offsets=[[1, 0.0, 0.0, 0.0]])
selection_13.configure(enable_shell_edge_faces=True)
selection_14 = pmx.create.selection_by_pick(
    'femodel', 'surfaces', [337.1875, 1.4267836639846379, 39.949042292205],
    'GeometrySurface', direction=[0.0, 0.0, 0.0], part_ids=[3],
    part_offsets=[[3, 0.0, 0.0, 0.0]])
selection_14.add_by_pick(
    [299.34999999999997, 1.4092570600102126, 39.458308440194124],
    'GeometrySurface', direction=[0.0, 0.0, 0.0], part_ids=[3], operation='Add',
    part_offsets=[[3, 0.0, 0.0, 0.0]])
selection_14.add_by_pick(
    [304.35, 1.4267836639846379, 39.949042292205], 'GeometrySurface',
    direction=[0.0, 0.0, 0.0], part_ids=[3], operation='Add',
    part_offsets=[[3, 0.0, 0.0, 0.0]])
selection_14.add_by_pick(
    [320.54999999999995, 1.4267836639846379, 39.949042292205],
    'GeometrySurface', direction=[0.0, 0.0, 0.0], part_ids=[3], operation='Add',
    part_offsets=[[3, 0.0, 0.0, 0.0]])
selection_14.add_by_pick(
    [344.0, 1.7735713600920251, 49.65887896044913], 'GeometrySurface',
    direction=[0.0, 0.0, 0.0], part_ids=[3], operation='Add',
    part_offsets=[[3, 0.0, 0.0, 0.0]])
selection_14.configure(enable_shell_edge_faces=True)
pmx.model.constraints.add_tie(
    'Solid_part-1_to_Solid_part-3-1', selection_13, selection_14,
    position_tolerance=1.0, adjust=True)
selection_15 = pmx.create.selection_by_pick(
    'femodel', 'surfaces',
    [2.250000000000187, 1.1708326983344626, 40.238909923613747],
    'GeometrySurface', direction=[0.0, 0.0, 0.0], part_ids=[1],
    part_offsets=[[1, 0.0, 0.0, 0.0]])
selection_15.add_by_pick(
    [17.558823529412003, 1.1628965782095, 39.966163165425371],
    'GeometrySurface', direction=[0.0, 0.0, 0.0], part_ids=[1], operation='Add',
    part_offsets=[[1, 0.0, 0.0, 0.0]])
selection_15.add_by_pick(
    [0.0, 1.54217399914995, 53.001082670997256], 'GeometrySurface',
    direction=[0.0, 0.0, 0.0], part_ids=[1], operation='Add',
    part_offsets=[[1, 0.0, 0.0, 0.0]])
selection_15.configure(enable_shell_edge_faces=True)
selection_16 = pmx.create.selection_by_pick(
    'femodel', 'surfaces', [6.8125, 39.949042292205, 1.4267836639846379],
    'GeometrySurface', direction=[0.0, 0.0, 0.0], part_ids=[2],
    part_offsets=[[2, 0.0, 0.0, 0.0]])
selection_16.add_by_pick(
    [44.65, 39.458308440194124, 1.4092570600102126], 'GeometrySurface',
    direction=[0.0, 0.0, 0.0], part_ids=[2], operation='Add',
    part_offsets=[[2, 0.0, 0.0, 0.0]])
selection_16.add_by_pick(
    [39.65, 39.949042292205, 1.4267836639846379], 'GeometrySurface',
    direction=[0.0, 0.0, 0.0], part_ids=[2], operation='Add',
    part_offsets=[[2, 0.0, 0.0, 0.0]])
selection_16.add_by_pick(
    [23.45, 39.949042292205, 1.4267836639846379], 'GeometrySurface',
    direction=[0.0, 0.0, 0.0], part_ids=[2], operation='Add',
    part_offsets=[[2, 0.0, 0.0, 0.0]])
selection_16.add_by_pick(
    [1.4033912920652377E-15, 49.65887896044913, 1.7735713600920251],
    'GeometrySurface', direction=[0.0, 0.0, 0.0], part_ids=[2], operation='Add',
    part_offsets=[[2, 0.0, 0.0, 0.0]])
selection_16.configure(enable_shell_edge_faces=True)
pmx.model.constraints.add_tie(
    'Solid_part-1_to_Solid_part-2-1', selection_15, selection_16,
    position_tolerance=1.0, adjust=True)
pmx.model.constraints.remove(['Solid_part-1_to_Solid_part-3'])
pmx.model.constraints.remove(['Solid_part-1_to_Solid_part-2'])
pmx.save(_output('shell_endcap_0p25.pmx'))
pmx.model.geometry.parts.add_compound(
    ['Solid_part-3', 'Solid_part-2', 'Solid_part-1'])
pmx.model.mesh.generate(['Compound-1'])
pmx.export_mesh(
    ['Solid_part-6', 'Solid_part-5', 'Solid_part-4'], _output('COMP.inp'))
selection_17 = pmx.create.selection_by_pick(
    'geometry', 'parts',
    [138.17078375687873, 30.925308702897603, 35.36917320964676], 'GeometryPart',
    direction=[0.0, 0.0, -1.0], part_ids=[6], precision=8.30893030532809)
selection_17.add_by_area(
    [[7.6018791198730469, 31.151052474975586, 99.14599609375, -1.0, 0.0, 0.0],
     [8.78886890411377, 32.338043212890625, -51.868991851806641, 1.0, 0.0, 0.0],
     [8.78886890411377, 31.151052474975586, -51.868991851806641, 0.0, -1.0,
      0.0],
     [7.6018791198730469, 32.338043212890625, 99.14599609375, 0.0, 1.0, 0.0],
     [8.78886890411377, 32.338043212890625, 99.14599609375, 0.0, 0.0, 1.0],
     [7.6018791198730469, 31.151052474975586, -51.868991851806641, 0.0, 0.0,
      -1.0]],
    'GeometryPart', part_ids=[5], operation='Add')
selection_17.add_by_area(
    [[7.6018791198730469, 31.151052474975586, 99.14599609375, -1.0, 0.0, 0.0],
     [8.78886890411377, 32.338043212890625, -51.868991851806641, 1.0, 0.0, 0.0],
     [8.78886890411377, 31.151052474975586, -51.868991851806641, 0.0, -1.0,
      0.0],
     [7.6018791198730469, 32.338043212890625, 99.14599609375, 0.0, 1.0, 0.0],
     [8.78886890411377, 32.338043212890625, 99.14599609375, 0.0, 0.0, 1.0],
     [7.6018791198730469, 31.151052474975586, -51.868991851806641, 0.0, 0.0,
      -1.0]],
    'GeometryPart', part_ids=[6], operation='Add')
selection_17.add_by_area(
    [[344.70706176757813, 31.151052474975586, 99.14599609375, -1.0, 0.0, 0.0],
     [345.89404296875, 32.338043212890625, -51.868991851806641, 1.0, 0.0, 0.0],
     [345.89404296875, 31.151052474975586, -51.868991851806641, 0.0, -1.0, 0.0],
     [344.70706176757813, 32.338043212890625, 99.14599609375, 0.0, 1.0, 0.0],
     [345.89404296875, 32.338043212890625, 99.14599609375, 0.0, 0.0, 1.0],
     [344.70706176757813, 31.151052474975586, -51.868991851806641, 0.0, 0.0,
      -1.0]],
    'GeometryPart', part_ids=[4], operation='Add')
selection_17.configure(limit_to='FirstMesherType')
pmx.model.mesh.setup_items.add_meshing_parameters(
    'Meshing_Parameters-2', selection_17, max_size=3.0, min_size=0.0,
    grading=0.3, elements_per_edge=2.0, elements_per_curve=2.0,
    second_order=True, midside_nodes_on_geometry=False, relative_size=False,
    split_compound_mesh=False, merge_compound_parts=False, merge_cells=True)
pmx.model.mesh.generate(
    ['Compound-1', 'Solid_part-3', 'Solid_part-2', 'Solid_part-1'])
pmx.export_mesh(
    ['Solid_part-6', 'Solid_part-5', 'Solid_part-4'], _output('COMP3.inp'))
