# minimal PrePoMax script smoke test
print('hello from PrePoMax script')
print('model open:', pmx.model is not None if hasattr(pmx, 'model') else 'no model')
print('parts:', [p.name for p in pmx.model.parts])
