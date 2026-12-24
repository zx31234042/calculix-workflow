# Clean PrePoMax rebuild (official pmx API): STEP -> Compound -> 3 mm mesh -> export inp
# Run: PrePoMax.com --script prepomax_clean_rebuild.py -g No -x Yes -w <empty dir> --onPrompt Accept

step_path = r'C:\Users\zx312\prepomax_test\shell_endcap_0p25.step'
out_inp = r'D:\work\20261021 磁学耐压壳体\tools\ccx\run_compound\COMP3_clean.inp'
out_pmx = r'D:\work\20261021 磁学耐压壳体\tools\prepomax_clean_rebuild.pmx'

pmx.model.properties.unit_system = 'MM_TON_S_C'
pmx.model.properties.model_space = 'ThreeD'

pmx.import_file(step_path)
print('imported parts:', [p.name for p in pmx.model.parts])

# make a compound of the three imported parts (conforming mesh later, no Tie needed)
pmx.model.geometry.parts.add_compound(['Solid_part-3', 'Solid_part-2', 'Solid_part-1'])
print('after compound:', [p.name for p in pmx.model.parts])

# selection of the compound's sub-parts (same geometric picks as the recorded session)
sel = pmx.create.selection_by_ids('geometry', 'parts', 'parts', [4, 5, 6])
sel.configure(limit_to='FirstMesherType')

pmx.model.mesh.setup_items.add_meshing_parameters(
    'Meshing_Parameters-3mm', sel, max_size=3.0, min_size=0.0,
    grading=0.3, elements_per_edge=2.0, elements_per_curve=2.0,
    second_order=True, midside_nodes_on_geometry=False, relative_size=False,
    split_compound_mesh=False, merge_compound_parts=False, merge_cells=True)

pmx.model.mesh.generate(['Compound-1'])
print('mesh counts:', pmx.model.nodes.count, pmx.model.elements.count)

pmx.export_mesh(['Solid_part-6', 'Solid_part-5', 'Solid_part-4'], out_inp)
pmx.save(out_pmx)
print('clean rebuild done:', out_inp)
