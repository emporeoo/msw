def _guest_observe(gate):
    import hashlib
    import json
    import os
    import re
    import game3d
    original_send = gate._connect_server

    def send(auth_msg=''):
        path = os.path.join(game3d.get_doc_dir(), 'project-guest-v1')
        with open(path, 'rb') as stream:
            credential = stream.read()
        if re.match(r'^[0-9a-f]{64}\Z', credential) is None:
            raise RuntimeError('PHASE6B invalid project guest document')
        print('PHASE6B_GUEST_ASSOC ' + json.dumps(dict(deviceid=gate._get_device_id(),
            guest_hash=hashlib.sha256(credential).hexdigest())))
        return original_send(auth_msg)

    gate._connect_server = send
    from mbengine.common.EntityFactory import EntityFactory
    klass = EntityFactory.instance().get_entity_class('PlayerAvatar')
    original_init = klass.init_from_dict

    def init(self, data):
        result = original_init(self, data)
        print('PHASE6B_PLAYER_PROFILE ' + json.dumps(dict(account=self.account, aid=self.aid,
            role_guid=self.role_guid, region=self.region, name=self.name, level=self.level,
            entity_id=str(self.id), profile=data)))
        return result

    klass.init_from_dict = init
