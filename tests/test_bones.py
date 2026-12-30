"""The bones for KivEnt: load_rig brings a whole character at once"""
import shutil

from world import RIGBY, World


def test_load_rig(tmp_path):
    # The game already has a picture with the name fighter.png
    atlas = (RIGBY / 'fighter.atlas').read_text('utf-8')
    (tmp_path / 'friend.atlas').write_text(
        atlas.replace('fighter.png', 'friend.png'), 'utf-8')
    for end in 'json', 'png':
        shutil.copy(RIGBY / f'fighter.{end}', tmp_path / f'friend.{end}')

    world = World()
    rig = world.system.load_rig('friend', tmp_path / 'friend.json')
    assert 'kick' in rig.moves
    number = world.system.add_character('friend', (100, 100), 'kick')
    world.game.update(1 / 60)
    assert world.game.entities[number].skeleton.move == 'kick'
