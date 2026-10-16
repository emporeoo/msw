"""The zero-argument map-visual notification after bounded static construction."""
from .hero_select import notify_frame


def map_init_frame(session, hall):
    startup = session.startup
    if startup is None:
        raise ValueError('map initialization requires startup')
    startup.check_playing(session, hall)
    world = startup.world
    if (startup.map_init_sent or len(startup.actors) != 10 or world is None
            or len(world.heroes) != 10 or not world.buildings_initialized or not world.grasses_initialized):
        raise ValueError('map initialization requires complete static startup exactly once')
    startup.map_init_sent = True
    startup.post_map_init_boundary = True
    return notify_frame(409)
