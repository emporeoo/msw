_phase5c_originals = {}


def _phase5c_observe(gate):
    import binascii
    from mbengine.common.EntityFactory import EntityFactory
    from mbengine.common.EntityManager import EntityManager
    from mbengine.common.RpcIndex import RpcIndexer

    klass = EntityFactory.instance().get_entity_class('AccountAvatar')
    # KCP fallback builds another gate using the same entity class.
    originals = _phase5c_originals.setdefault(klass, (klass.__init__, klass.init_from_dict, klass.on_entity_creation))
    print('PHASE5C_BUILD class=%r class_index=%r recv_salt=%r registry=%r init_code=%s' %
          (klass.__name__ if klass else None, RpcIndexer.RPC2INDEX.get('AccountAvatar'),
           RpcIndexer.RECV_RPC_SALT, sorted(str(k) for k in EntityManager._entities),
           binascii.hexlify(originals[1].im_func.func_code.co_code)))

    def snapshot(where):
        rows = []
        for eid, entity in EntityManager._entities.items():
            proxy = getattr(entity, 'server', None)
            rows.append((str(eid), entity.__class__.__name__, proxy.__class__.__name__ if proxy else None,
                         proxy is not None and proxy.stub is gate, proxy is not None and proxy.owner is entity))
        print('PHASE5C_STATE %s status=%r con_type=%r compressor=%r encrypted=%r received_seq=%r registry=%r account_present=%r player_present=%r login_step=%r stage=%r' %
              (where, gate.status, gate.con_type, gate.compressor, gate.encrypted, gate.received_seq,
               rows, getattr(__builtin__.genv, 'account', None) is not None,
               getattr(__builtin__.genv, 'player', None) is not None,
               __builtin__.genv.login_step, __builtin__.genv.stage_state))

    original_reply = gate.connect_reply
    original_create = gate.create_entity
    original_init, original_dict, original_created = originals

    def reply(typ, eid, extra):
        result = original_reply(typ, eid, extra)
        snapshot('after_connect_reply')
        if gate.status == 5 and gate.con_type == 1 and gate.compressor and not gate.encrypted:
            print('PHASE5C_CONNECTED class_index=%r class_name=%r registry_empty=%r received_seq=%r' %
                  (RpcIndexer.RPC2INDEX.get('AccountAvatar'), klass.__name__, not EntityManager._entities, gate.received_seq))
        return result

    def constructor(self, entityid=None):
        result = original_init(self, entityid)
        print('PHASE5C_CONSTRUCTOR id=%s login_entries=%r is_doing_login=%r login_in_combat=%r hall_net_status=%r in_tutorial_map=%r roll_name_times=%r' %
              (self.id, self.login_entries, self.is_doing_login, self.login_in_combat,
               self.hall_net_status, self.in_tutorial_map, self.roll_name_times))
        return result

    def initialize(self, info):
        print('PHASE5C_INIT_FROM_DICT id=%s info=%r' % (self.id, info))
        return original_dict(self, info)

    def created(self):
        result = original_created(self)
        print('PHASE5C_ENTITY_CREATED id=%s server=%s stub_is_gate=%r owner_is_self=%r' %
              (self.id, self.server.__class__.__name__, self.server.stub is gate, self.server.owner is self))
        return result

    def create(raw, index, eid, info):
        print('PHASE5C_CREATE_DISPATCH raw_hex=%s index=%r eid_hex=%s info_hex=%s' %
              (binascii.hexlify(raw), index, binascii.hexlify(eid), binascii.hexlify(info)))
        snapshot('before_create_entity')
        try:
            return original_create(raw, index, eid, info)
        finally:
            snapshot('after_create_entity')

    klass.__init__ = constructor
    klass.init_from_dict = initialize
    klass.on_entity_creation = created
    gate.connect_reply = reply
    gate.create_entity = create
    snapshot('gate_created')
