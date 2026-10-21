"""Independent tangency inputs around the registered collision radii."""
def cases():
    rows=[]
    for typ in [2,4]:
        for offset in [-9.501,-9.5,-9.499,9.499,9.5,9.501]:
            rows.append(dict(id='grazing-%s-%s'%(typ,str(offset).replace('.','p')),kind='bullet',
                             bullet_type=typ,mode='unit',target_offset_z=offset))
    return rows
