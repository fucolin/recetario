import copy
import unittest

from vincular_ingredientes import validate_links, with_recipe_cards


class RecipeLinksTest(unittest.TestCase):
    def setUp(self):
        self.generic = {'id': 'cm-ing-000095', 'nombre': 'Guisantes'}
        self.frozen = {'id': 'cm-ing-000157', 'nombre': 'Guisantes congelados'}
        self.registry = {'schemaVersion': 1, 'nextNumber': 96, 'products': [self.generic]}

    def recipe(self, ref):
        return {'esquema': 'recetario-1.1',
                'ingredientes': [{'nombre': 'guisantes congelados', 'catalogo_ref': ref}],
                'ingredientes_basicos': [ref]}

    def test_generic_cannot_cover_frozen_format(self):
        with self.assertRaisesRegex(ValueError, 'no acredita el formato'):
            validate_links(self.recipe(self.generic['id']), self.registry)

    def test_confirmed_generic(self):
        recipe = self.recipe(self.generic['id'])
        line = recipe['ingredientes'][0]
        line['generico_confirmado'] = {'ingrediente': line['nombre'], 'id': self.generic['id']}
        validate_links(recipe, self.registry)
        line['generico_confirmado']['id'] = self.frozen['id']
        with self.assertRaisesRegex(ValueError, '¿Quieres vincularlo'):
            validate_links(recipe, self.registry)

    def test_only_the_chosen_live_product_enters_the_public_registry(self):
        unrelated = {'id': 'cm-ing-000158', 'nombre': 'Otra ficha'}
        live = {card['id']: card for card in (self.frozen, unrelated)}
        recipe = self.recipe(self.frozen['id'])
        result = with_recipe_cards(self.registry, live, recipe)
        self.assertEqual(result['products'], [self.generic, self.frozen])
        self.assertEqual(result['nextNumber'], 158)
        validate_links(recipe, result)

    def test_existing_unmodified_links_are_left_for_review(self):
        saved = self.recipe(self.generic['id'])
        validate_links(saved, self.registry, copy.deepcopy(saved))
        with self.assertRaisesRegex(ValueError, 'no acredita el formato'):
            validate_links(saved, self.registry, {'ingredientes': []})

    def test_explicit_alias_can_link_a_culinary_name(self):
        card = {'id': 'cm-ing-000011', 'nombre': 'Boniato', 'aliases': ['Boniato pelado']}
        registry = {**self.registry, 'products': [card]}
        recipe = {'esquema': 'recetario-1.1', 'ingredientes_basicos': [card['id']],
                  'ingredientes': [{'nombre': 'boniato pelado', 'catalogo_ref': card['id']}]}
        validate_links(recipe, registry)

    def test_only_an_existing_exact_match_can_override_the_generic_name(self):
        registry = {**self.registry, 'nextNumber': 158, 'products': [self.generic, self.frozen]}
        with self.assertRaisesRegex(ValueError, self.frozen['id']):
            validate_links(self.recipe(self.generic['id']), registry)


if __name__ == '__main__':
    unittest.main()
