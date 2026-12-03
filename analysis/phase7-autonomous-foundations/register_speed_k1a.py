"""Register the 7K-1A speed consumer and kit-owned fountain damping; prior tools unchanged."""
import register_inborn_k1a as previous

previous.previous.previous.previous.previous.previous.C_SCOPE.update({
    'server/combat_gateway/kit_speed.py':
        '7K-1A source _ModUnitAttr_Speed consumer on the human lane mover (round/floor) and kit-owned fountain '
        'damping; native SetSpeed exact on speed_k1a fixtures; AI movers and non-neutral clocks refused',
    'server/combat_gateway/kit_speed_data.json':
        '7K-1A pinned speed consumer constants, SpeedSpecialModify limits and fountain buff 100025 damping row',
})


if __name__ == '__main__':
    previous.previous.previous.previous.previous.previous.main()
