print('PHASE7K0_EPOCH __EPOCH__')

def _phase7k0_observe():
    import __builtin__, json, game3d, os, traceback
    import gcore.bases.notify_manager as notify
    klass=notify.NotifyManager
    if getattr(klass,'_phase7k0_observed',False):return
    klass._phase7k0_observed=True
    path=os.path.join(game3d.get_doc_dir(),'phase7k0-trace.jsonl')
    count=[0]
    def clean(v,depth=0):
        if v is None or isinstance(v,(bool,int,long,float,basestring)):return v
        if depth>5:return dict(type=type(v).__name__)
        if isinstance(v,dict):return {str(k):clean(x,depth+1) for k,x in v.iteritems()}
        if isinstance(v,(tuple,list)):return [clean(x,depth+1) for x in v]
        if hasattr(v,'guid'):return dict(type=type(v).__name__,guid=v.guid,unit_type=getattr(v,'type',None))
        if all(hasattr(v,a) for a in ['x','y','z']):return dict(type=type(v).__name__,x=v.x,y=v.y,z=v.z)
        return dict(type=type(v).__name__)
    def states():
        core=__builtin__.__dict__.get('core_env')
        visual=__builtin__.__dict__.get('visual_env')
        main=getattr(visual,'main_unit',None)
        if core is None or main is None:return None
        unit=core.unit_system.unit_mgr.FindUnit(main.guid,find_dead=True)
        if unit is None:return None
        return dict(hero=getattr(unit,'hero_id',None),guid=unit.guid,
            hp=getattr(unit,'health',None),shield={str(k):sum(getattr(e,'attr_value',0) for e in v)
                for k,v in getattr(unit,'shield_type_dict',{}).iteritems()},
            buffs=sorted(getattr(unit,'buff_dict',{})),cooldowns=clean(getattr(unit,'spell_cur_cooldown',{})),
            level=getattr(unit,'lv',None),position=clean(unit.position))
    def record(kind,**values):
        try:
            core=__builtin__.__dict__.get('core_env')
            values.update(kind=kind,sequence=count[0],core_tick=getattr(core,'total_tick_time',None))
            count[0]+=1
            if count[0]>150000:return
            with open(path,'a') as stream:stream.write(json.dumps(clean(values),sort_keys=True)+'\n')
        except Exception:
            print('PHASE7K0_OBSERVER_ERROR '+traceback.format_exc())
    def snapshot():
        try:return states()
        except Exception:return dict(observer_state_error=traceback.format_exc())
    def wrap(name):
        original=getattr(klass,name)
        def observed(self,*args,**kwargs):
            record('notify',route=name,args=args,kwargs=kwargs,sync=self._is_sync,server=self._is_svr,state=snapshot())
            return original(self,*args,**kwargs)
        setattr(klass,name,observed)
    for name in ['NotifyServer','NotifyAll','NotifyOne','NotifyFaction']:wrap(name)
    def wrap_event(klass):
        original=klass.eventPublish
        def observed(self,event,**kwargs):
            record('event',unit=getattr(self,'guid',None),event=event,args=kwargs)
            return original(self,event,**kwargs)
        klass.eventPublish=observed
    def ensure():
        try:
            import gcore.bases.notify_manager as current
            if not getattr(current.NotifyManager,'_phase7k0_observed',False):
                _phase7k0_observe()
                return
            core=__builtin__.__dict__.get('core_env')
            visual=__builtin__.__dict__.get('visual_env')
            main=getattr(visual,'main_unit',None)
            if core is not None and main is not None:
                unit=core.unit_system.unit_mgr.FindUnit(main.guid,find_dead=True)
                if unit is not None and not getattr(type(unit),'_phase7k0_event_observed',False):
                    wrap_event(type(unit))
                    type(unit)._phase7k0_event_observed=True
                    record('unit_event_observer_installed')
        except Exception:
            pass
        __builtin__.hall_env.timer_mgr.NewTimer(500,0,ensure)
    __builtin__.hall_env.timer_mgr.NewTimer(500,0,ensure)
    record('installed',read_only=True,rng_seeded=False,state_staged=False)
    try:
        import inspect
        from gcore.bases.notify import Notify
        class PackerProbe(object):
            @staticmethod
            def RunNotify(value, optional=None):pass
        spec=inspect.getargspec(PackerProbe.RunNotify)
        record('packer_probe',spec_type=type(spec).__name__,spec_callable=callable(spec),
               input=[7,None],output=Notify.NewPackParams(PackerProbe,7,None))
    except Exception:
        record('packer_probe_error',error=traceback.format_exc())
