def _phase7k0_explore():
    import mapper, game3d, json, os, traceback
    result = dict(constants={}, functions={}, errors=[])
    try:
        for name in dir(mapper):
            value = getattr(mapper, name)
            if callable(value):
                result['functions'][name] = getattr(value, '__doc__', None)
            elif isinstance(value, (int, float, str)):
                result['constants'][name] = value
        result['create'] = mapper.Create('', '5v5_marvel', 0)
        mapper.SetFPS(30)
        mapper.SetRunEnv(mapper.RUN_ENV_SERVER)
        mapper.SetObstacleTable({(0, 12): 0, (1, 13): 0})
        result['config'] = mapper.GetCommonConfiguration()
    except Exception:
        result['errors'].append(traceback.format_exc())
    finally:
        try:
            mapper.Terminate()
        except Exception:
            pass
    with open(os.path.join(game3d.get_doc_dir(), 'phase7k0-explore.json'), 'w') as stream:
        stream.write(json.dumps(result, default=repr))
    print('PHASE7K0_EXPLORE_DONE')
_phase7k0_explore()
