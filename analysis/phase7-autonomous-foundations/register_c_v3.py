"""Extend the preserved C registration tool for the scoped generic notification service."""
import register_c_v2 as previous

previous.C_SCOPE.update({
    'server/combat_gateway/kit_notify.py': '7K-1A generic wire packing from pinned opcodes; retain supplied defaults and refuse four custom packers',
    'server/combat_gateway/kit_notify_data.json': '7K-1A frozen629-class opcode/custom-packer inventory and installed trailing-None source contract',
    'server/combat_gateway/kit_hooks.py': '7K-1A source named-hook callback records, priority/expiry/mutation dispatch and bound-owner cleanup',
    'server/combat_gateway/kit_hook_data.json': '7K-1A pinned ECbEvent names and event_comp/EventCallback source contracts',
})


if __name__ == '__main__':
    previous.main()
