"""Rig by the stable object labels in the book's editable Blender scenes."""
def face(path,part):
    if any(x.startswith(('Lacquered bead','Window reflection')) for x in path):return part+'/eyes'
    if any(x.startswith(('Whisper','Lower lip','Open mouth')) for x in path):return part+'/mouth'
    return part

def part(number,path):
    items=[x.split('.')[0] for x in path]
    def has(*names):return any(x in items for x in names)
    def named(prefix):return next((x for x in items if x.startswith(prefix)),'')
    if has('Edit_Child','Edit_Adult'):
        if has('Little one'):return face(items,'child/head')
        if has('Checked pyjamas','Edit_Scarf','Folded scarf'):return 'child/chest'
        if has('Hand_write_R'):return 'pen'
        if has('Hand_receive_L'):return 'child/palm'
        if has('Edit_SockWish'):return 'sock'
        return 'child'
    if has('Edit_Mother'):
        if has('Mother portrait'):return face(items,'mother/head')
        if has('Hand_steady_R'):return 'mother/pat'
        return 'mother'
    if has('Edit_Deskmate'):
        if has('Classmate'):return face(items,'pal/lean/head')
        if has('Hand_steady_R') or 'Raglan.001' in path:return 'pal/lean/whisper'
        if has('Leaning in'):return 'pal/lean'
        return 'pal'
    if has('Edit_Visitor'):
        base=named('Base_')
        if base:return 'visitor/'+base
        if number==66 and has('Crown locks','Soft fringe','Wool foundation'):return 'visitor/Base_wig'
        if has('Snowmaker','Wear_beard','Wear_hat','Wear_wig','Wear_glasses'):return face(items,'visitor/head')
        if has('Reflected wrist'):return 'visitor/wrist'
        if has('Palm') and number==61:return 'visitor/palm'+str(int('Palm.001' in path))
        return 'visitor'
    if named('Edit_Rack_'):return 'rack/'+named('Edit_Rack_')[10:]
    if has('Edit_StarGlove'):return 'wrist' if has('Reader wrist') else 'sleeve'
    if has('Edit_Courier'):return face(items,'courier/head') if has('Courier head') else 'courier'
    if has('Edit_Reindeer'):
        if has('Listening'):return 'deer/head'
        return 'deer'
    if has('Edit_Skylight') and has('Pine needle cutout'):return 'firstsnow'
    if has('Edit_Skylight') and has('Leaf'):
        return 'roof/'+str(int(next(x for x in path if x.startswith('Leaf')).split('.')[-1] if 'Leaf' not in path else 0))
    if has('Hinged sash') and number==60:return 'sash'+str(int('Hinged sash.001' in path))
    if has('Edit_Cyclist'):return 'cyclist'
    if has('Edit_Hand'):return 'hand'+str(int('Edit_Hand.001' in path))
    if number==54 and path[-1].startswith('bud.'):
        i=int(path[-1][4:])
        if 350<=i<=355:return 'ice'+str((i-350)//2)
        if 356<=i<=359:return 'drops'
    if has('Edit_Contract'):return 'contract'
    if number==43 and has('Short half','bud') and has('Edit_Eraser'):return 'eraser/short'
    if has('Edit_CurledWish'):return 'wish'
    if has('Edit_Train','Edit_Wagon'):return 'train'
    for prop in ['Cat','Cutout','FloralQuilt','Pen','BluePen','Stocking','SockWish','Invitation','Lamp',
                 'Letter','Snow','Flurry','Glove','Seal','GoldenPath','Cloud','Bell','Fire','Wind','Paper',
                 'Mist','Stool','Eraser','Card','Postmark','Fir','TreeBase','Thread','Pendant']:
        if has('Edit_'+prop):return {'BluePen':'pen','SockWish':'sock'}.get(prop,prop.lower())
    if has('Passing student'):return 'student'
    return 'set'

def costume(number,path):
    return next(('visitor/'+x.split('.')[0] for x in path if x.startswith('Wear_')),None)

