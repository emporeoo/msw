"""Register the two source speed DOT rows and slow-count bookkeeping."""
import register_speed_k1a
import register_c_v2 as register_c

register_c.C_SCOPE.update({
    'server/combat_gateway/kit_buff_speed_dot_data.json':
        '7K-1A two pinned periodic DOT rows with speed reduction; neutral registered heroes only; no module activation',
})
register_c.C_SCOPE['server/combat_gateway/kit_speed.py'] += '; source buff_reduce_speed_count bookkeeping'
register_c.C_SCOPE['server/combat_gateway/kit_buff_callbacks.py'] += '; two speed-dependent rows on reviewed human consumer'


if __name__ == '__main__':
    register_c.main()
