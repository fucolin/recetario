import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import yaml
import vincular_ingredientes as links
from catalogue_contract import WATER, PASTA_WATER, preparation_water, validate

registry = json.loads(links.REGISTRY.read_text())


class WaterTests(unittest.TestCase):
    def test_aliases(self):
        for name in [' AGUA ', 'Agua de coccion DE LA pasta', *links.index_registry(registry)[WATER]['aliases']]:
            self.assertEqual(preparation_water(name), WATER)
        for name in ['agua con gas', 'agua mineral', 'aguacate', 'agua o caldo de pollo']:
            self.assertIsNone(preparation_water(name))

    def test_drinking_water(self):
        for number, name in enumerate(['Agua mineral', 'Agua con gas'], 900001):
            ref = f'cm-ing-{number}'
            card = dict(id=ref, nombre=name)
            data = dict(registry, products=registry['products']+[card], nextNumber=number+1)
            line = dict(nombre=name, catalogo_ref=ref)
            recipe = dict(esquema='recetario-1.1', ingredientes=[line], ingredientes_basicos=[ref])
            links.validate_links(recipe, data)
            line['catalogo_ref'] = WATER
            with self.assertRaisesRegex(ValueError, 'reservada'):
                links.validate_links(recipe, data)

    def test_save(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            catalog = root / 'live.json'
            catalog.write_text(json.dumps(dict(schemaVersion=1, source='casa-marisa-catalogue',
                                               products=[registry['products'][0]])))
            master = root / 'prueba.md'
            store = root / 'registro.json'
            store.write_bytes(links.REGISTRY.read_bytes())
            master.write_text("""---
esquema: recetario-1.1
id: prueba
ingredientes_basicos: [cm-ing-000001]
ingredientes:
- nombre: Aceite de oliva
  catalogo_ref: cm-ing-000001
- nombre: agua de cocción de la pasta # mantener
  cantidad_min: 30
- nombre: agua o caldo de pollo
  seleccion: una
  alternativas:
  - {nombre: agua}
  - {nombre: caldo de pollo, catalogo_ref: cm-ing-000016}
---
Texto de la receta.
""")
            with patch.object(links,'ROOT',root), patch.object(links,'REGISTRY',store), patch('sys.argv',['tool','guardar',str(master),'--catalogo',str(catalog)]):
                links.main()
                result = master.read_text()
                links.main()
                self.assertEqual(result, master.read_text())
                self.assertIn('# mantener', result)
                data = json.loads(master.with_suffix('.json').read_text())
                self.assertEqual(yaml.safe_load(result.split('---')[1]), data)
                _, pasta, choice = data['ingredientes']
                self.assertEqual((pasta['catalogo_ref'], pasta['cantidad_min']), (WATER, 30))
                self.assertNotIn('catalogo_ref', choice)
                self.assertEqual([x['catalogo_ref'] for x in choice['alternativas']], [WATER,'cm-ing-000016'])
                self.assertEqual(json.loads(store.read_text()), registry)

    def test_legacy_and_conflict(self):
        recipe = json.loads((links.ROOT/'gambas-ajillo-pasta.json').read_text())
        line = next(i for i in recipe['ingredientes'] if i['nombre']=='agua de cocción de la pasta')
        line['catalogo_ref'] = PASTA_WATER
        validate(recipe, registry)
        links.validate_links(recipe, registry, recipe)
        updated, _ = links.resolve_water_yaml(yaml.safe_dump(recipe))
        links.validate_links(updated, registry)
        line['catalogo_ref'] = 'cm-ing-000001'
        with self.assertRaisesRegex(ValueError, WATER):
            links.validate_links(recipe, registry, recipe)


if __name__ == '__main__':
    unittest.main()
