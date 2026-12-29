"""The touch areas of a character: where the body can be hit"""
import copy
import re

NAME = re.compile(r'[a-z][a-z0-9_]*')
MOST_AREAS = 24
# The touch areas of a character with the bones of the fighter
FIGHTER = [
    dict(name='head', bone='head', start=10, end=36, radius=16),
    dict(name='chest', bone='chest', start=4, end=50, radius=20),
    dict(name='belly', bone='hip', start=-4, end=26, radius=19),
    dict(name='sword', bone='sword', start=16, end=108, radius=4)]
for _side in 'back', 'front':
    FIGHTER += [
        dict(name=f'thigh_{_side}', bone=f'thigh_{_side}', start=10, end=74,
             radius=14),
        dict(name=f'shin_{_side}', bone=f'shin_{_side}', start=4, end=70,
             radius=10),
        dict(name=f'foot_{_side}', bone=f'foot_{_side}', start=-4, end=24,
             radius=9),
        dict(name=f'arm_{_side}', bone=f'lower_arm_{_side}', start=14, end=44,
             radius=8),
        dict(name=f'hand_{_side}', bone=f'hand_{_side}', start=2, end=14,
             radius=9)]


def label(name):
    """'hand_front' is 'Front hand'"""
    *words, last = name.split('_')
    if words and last in ('front', 'back'):
        words.insert(0, last)
    else:
        words.append(last)
    return ' '.join(words).capitalize()


def usual(bones):
    """The touch areas for a body with these names of bones"""
    return copy.deepcopy([area for area in FIGHTER if area['bone'] in bones])


class Areas:
    """What you can do with the touch areas of a document. It needs body,
    all_areas (a list that can be changed), and hits_with()."""

    @property
    def areas(self):
        """Those that can be shown"""
        return [area for area in self.all_areas
                if area['bone'] in self.body.bones]

    def area(self, name):
        return next((area for area in self.areas if area['name'] == name),
                    None)

    def places_for_areas(self):
        """The bones that can have one"""
        return list(self.body.bones)

    def add_area(self, name, bone):
        if not NAME.fullmatch(name):
            raise ValueError('Use small letters, numbers and _ in the name, '
                             'for example left_ear')
        if any(area['name'] == name for area in self.all_areas):
            raise ValueError(f'There already is a touch area {name}')
        if len(self.all_areas) >= MOST_AREAS:
            raise ValueError(f'Only {MOST_AREAS} touch areas are possible')
        self.all_areas.append(
            dict(name=name, bone=bone, start=0, end=20, radius=10))

    def delete_area(self, name):
        used = [move for move, limb in self.hits_with().items()
                if limb == name]
        if used:
            raise ValueError(f'{", ".join(used)} hits with {label(name)}. '
                             'Choose something else there first.')
        self.all_areas[:] = [area for area in self.all_areas
                             if area['name'] != name]

    def drag_area(self, name, what, x, y):
        """what is 'start', 'end' or 'all'. x and y are seen from the bone,
        and for 'all', they are how far it moves."""
        area = self.area(name)
        if what == 'all':
            area['start'] = round(area['start'] + x, 2)
            area['end'] = round(area['end'] + x, 2)
            area['y'] = round(area.get('y', 0) + y, 2)
        else:
            area[what] = round(x, 2)

    def find_area(self, spots, x, y, areas=None):
        """The smallest touch area at this point, or None"""
        found = []
        for area in self.areas if areas is None else areas:
            a, b = self.body.local(spots[area['bone']], x, y)
            low, high = sorted((area['start'], area['end']))
            far = ((a - min(max(a, low), high)) ** 2
                   + (b - area.get('y', 0)) ** 2) ** .5
            if far <= area['radius']:
                found.append((area['radius'], area['name']))
        return min(found)[1] if found else None
