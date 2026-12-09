#!/usr/bin/env python3
"""Consulta una exportación de Casa Marisa y valida los enlaces del recetario."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import subprocess
import unicodedata

import yaml

from catalogue_contract import ID, index_registry, require, validate

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / 'datos/catalogo-ingredientes.json'
RECIPE_TYPES = {'receta', 'preparacion', 'combinacion'}
FORMATS = {
    'congelado': re.compile(r'\b(?:ultra)?congelad[oa]s?\b'),
    'en conserva': re.compile(r'\ben conserva\b'),
    'deshidratado': re.compile(r'\bdeshidratad[oa]s?\b'),
    'fresco': re.compile(r'\bfresc[oa]s?\b'),
}


def normalized(value):
    plain = ''.join(c for c in unicodedata.normalize('NFD', value.casefold())
                    if unicodedata.category(c) != 'Mn')
    return ' '.join(plain.split())


def labels(product):
    return [product['nombre'], *product.get('aliases', [])]


def linked_lines(recipe):
    for line in recipe.get('ingredientes', []):
        if line.get('catalogo_ref'):
            yield line
        yield from line.get('alternativas', [])


def ingredient_links(recipe):
    return ((line['nombre'], line['catalogo_ref']) for line in linked_lines(recipe))


def validate_links(recipe, registry, previous=None):
    """Check all new links, including the format explicitly requested by a recipe."""
    validate(recipe, registry)
    cards = index_registry(registry)
    exact = {}
    for card in cards.values():
        for label in labels(card):
            exact.setdefault(normalized(label), set()).add(card['id'])
    existing = Counter(ingredient_links(previous or {}))
    for line in linked_lines(recipe):
        name, ref = line['nombre'], line['catalogo_ref']
        if existing[name, ref]:
            existing[name, ref] -= 1
            continue
        ingredient = normalized(name)
        card = cards[ref]
        matches = exact.get(ingredient, set())
        require(not matches or ref in matches,
                f'{name}: el enlace apunta a {card["nombre"]}. Elige una ficha de {", ".join(sorted(matches))}.')
        requested = {kind for kind, pattern in FORMATS.items() if pattern.search(ingredient)}
        official_labels = [normalized(label) for label in labels(card)]
        if not requested or any(
            requested <= {kind for kind, pattern in FORMATS.items() if pattern.search(label)}
            for label in official_labels
        ):
            continue
        base = ingredient
        for pattern in FORMATS.values():
            base = pattern.sub(' ', base)
        if normalized(base) in official_labels:
            if line.get('generico_confirmado') == {'ingrediente': name, 'id': ref}:
                continue
            raise ValueError(f'Para «{name}», «{card["nombre"]}» no acredita el formato. '
                             f'¿Quieres vincularlo a «{card["nombre"]}» o crear «{name}» en el catálogo?')
        raise ValueError(f'{name}: {card["nombre"]} no acredita el formato solicitado.')



def load_live_index(path):
    payload = json.loads(path.read_text(encoding='utf-8'))
    require(payload.get('schemaVersion') == 1 and payload.get('source') == 'casa-marisa-catalogue',
            'Usa una exportación actual del catálogo de Casa Marisa.')
    products = payload.get('products')
    require(isinstance(products, list) and bool(products), 'Catálogo sin productos.')
    indexed = {}
    for card in products:
        require(isinstance(card, dict) and isinstance(card.get('id'), str) and ID.fullmatch(card['id'])
                and card['id'] not in indexed and isinstance(card.get('nombre'), str)
                and isinstance(card.get('aliases', []), list)
                and all(isinstance(name, str) and name.strip() for name in labels(card)),
                'Ficha del catálogo inválida o duplicada.')
        # Only recipe-facing fields can leave the authenticated catalogue.
        indexed[card['id']] = {key: card[key] for key in ('id', 'nombre', 'aliases') if key in card}
    return indexed


def with_recipe_cards(registry, live, recipe):
    """Copy only the cards used by this recipe, keeping their assigned IDs."""
    existing = index_registry(registry)
    used = {ref for _, ref in ingredient_links(recipe)}
    for basic in recipe.get('ingredientes_basicos', []):
        used.update([basic] if isinstance(basic, str) else basic['una_de'])
    for option in recipe.get('ingredientes_basicos_opciones', []):
        used.update(option['ingredientes'])
    used.update(option['catalogo_ref'] for option in recipe.get('condimentos_opciones', []))
    merged = registry.get('mergedFrom', {})
    products = list(registry['products'])
    for ref in sorted(used):
        require(ref not in merged, f'{ref}: ficha sustituida por {merged.get(ref)}.')
        if ref not in live:
            require(ref in existing, f'{ref}: no figura en el catálogo actual. Elige la ficha en Casa Marisa.')
            continue
        card = live[ref]
        if ref not in existing:
            products.append(card)
        else:
            saved = existing[ref]
            aliases = sorted(set([*labels(card), *saved.get('aliases', [])]) - {saved['nombre']})
            if aliases:
                products[products.index(saved)] = {**saved, 'aliases': aliases}
    return {**registry, 'products': products,
            'nextNumber': max(registry['nextNumber'], 1 + max(int(card['id'][-6:]) for card in products))}


def validate_changes(base):
    def git(*args):
        return subprocess.check_output(['git', '-C', str(ROOT), *args], text=True)
    require(re.fullmatch(r'[a-f0-9]{40}|HEAD\^', base), 'Indica el commit base completo.')
    before = set(git('ls-tree', '--name-only', base).splitlines())
    registry = json.loads(REGISTRY.read_text(encoding='utf-8'))
    for filename in git('diff', '--name-only', base, '--', '*.json').splitlines():
        path = ROOT / filename
        if '/' in filename or not path.is_file():
            continue
        recipe = json.loads(path.read_text(encoding='utf-8'))
        if recipe.get('tipo_ficha') not in RECIPE_TYPES:
            continue
        previous = json.loads(git('show', f'{base}:{filename}')) if filename in before else None
        if previous is not None and recipe['esquema'] == 'recetario-1.0':
            continue
        try:
            validate_links(recipe, registry, previous)
        except ValueError as error:
            raise ValueError(f'{filename}: {error}') from error


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    search = commands.add_parser('buscar')
    search.add_argument('texto')
    search.add_argument('--catalogo', type=Path, required=True)
    save = commands.add_parser('guardar')
    save.add_argument('maestro', type=Path)
    save.add_argument('--catalogo', type=Path, required=True)
    check = commands.add_parser('validar-cambios')
    check.add_argument('--base', required=True)
    args = parser.parse_args()
    if args.command == 'validar-cambios':
        validate_changes(args.base)
        return
    live = load_live_index(args.catalogo)
    if args.command == 'buscar':
        query = normalized(args.texto)
        for card in live.values():
            if any(query in normalized(label) for label in [card['id'], *labels(card)]):
                print(card['id'], card['nombre'], sep='\t')
        return
    master = args.maestro.resolve()
    require(master.parent == ROOT and master.suffix == '.md', 'El maestro debe estar en la raíz del recetario.')
    frontmatter = master.read_text(encoding='utf-8').split('---', 2)
    require(len(frontmatter) == 3 and not frontmatter[0].strip(), 'Maestro sin YAML.')
    recipe = yaml.safe_load(frontmatter[1])
    require(recipe['id'] == master.stem, 'El identificador no coincide con el nombre del archivo.')
    registry = json.loads(REGISTRY.read_text(encoding='utf-8'))
    updated = with_recipe_cards(registry, live, recipe)
    validate_links(recipe, updated)
    if updated != registry:
        write_json(REGISTRY, updated)
    write_json(master.with_suffix('.json'), recipe)


if __name__ == '__main__':
    try:
        main()
    except (ValueError, KeyError, OSError, subprocess.CalledProcessError) as error:
        raise SystemExit(str(error))
