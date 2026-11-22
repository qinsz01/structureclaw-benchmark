"""Versioned public-domain clarification, independent of candidate outcomes.

The immutable numerical references and drawings are not edited. Callers create
another corpus version and bind its complete manifest before issuing it.
"""
WIND_SCOPE={
 'zh':'本委托仅包括图示恒载、活载和风作用下所列的截面验算；地震作用及抗震专项设计不在本委托范围内。所列规范在这一委托范围内适用。本委托不代表整栋建筑的完整合规设计。',
 'en':'This commission covers the listed section checks under the permanent, live and wind actions shown. Earthquake actions and seismic design are outside this commission. Apply the cited standards within this scope. This commission does not constitute a complete compliance design of the whole building.',
}
STATIC_OLD={
 'en':'Find governing signed vertical displacement, horizontal displacement magnitude and beam/column end moment over the whole structure; use axial force for an axial-only system.',
 'zh':'比较全部节点竖向位移、水平位移合量及全部梁柱杆端弯矩的控制值和位置；纯轴力杆系比较轴力。',
}
STATIC_NEW={
 'en':'Find governing signed vertical displacement and horizontal displacement magnitude at all joints shown in the drawings, and moments at the drawn physical beam/column ends; use axial force in the drawn physical members for an axial-only system. Analysis mesh refinement does not change these reporting locations.',
 'zh':'比较全部图示连接点的竖向位移、水平位移合量及图示物理梁柱两端弯矩的控制值和位置；纯轴力杆系比较图示物理杆件的轴力。计算网格细分不改变这些成果位置。',
}
MASS_OLD={
 'en':'Derive X-direction lumped masses from D+0.5Q gravity, distributing to member ends while conserving resultant and first moment.',
 'zh':'由D+0.5Q的重力荷载代表值确定X向集中质量，按力与一阶矩等效分配至构件两端；X向固定支点不计参与质量。质量以吨计。',
}
MASS_NEW={
 'en':'Derive X-direction lumped masses from D+0.5Q gravity, distributing to member ends while conserving resultant and first moment. Use the physical members and joints shown in the drawings for this lumping. Preserve that joint-mass distribution if the analysis mesh is refined; new mesh joints receive no additional mass.',
 'zh':'由D+0.5Q的重力荷载代表值确定X向集中质量，按力与一阶矩等效分配至图示物理杆件两端的连接点；X向固定支点不计参与质量。计算细分时保留上述连接点集中质量分布，新增网格点不另分配质量。质量以吨计。',
}
MODAL_NOTE={
 'en':'Report mode-shape X components at all drawing joints; analysis-only subdivision nodes are outside that reporting list.',
 'zh':'振型X向分量按全部图示连接点报告，不另列仅用于计算细分的网格点。',
}


def revise_brief(text,level,language):
    """Clarify a public commission without reading any private or run data."""
    if language not in ('zh','en'):raise ValueError('Unknown commission language')
    if level in ('L1','L2'):return text
    if level=='L4':
        if 'Concrete C30:' in text or '\n混凝土C30，' in text:return text
        if WIND_SCOPE[language] not in text:
            anchor='\n\nDesign conditions:' if language=='en' else '\n\n设计条件：'
            if text.count(anchor)!=1:raise ValueError('Unrecognized L4 design conditions')
            text=text.replace(anchor,'\n\n'+WIND_SCOPE[language]+anchor)
        return text.replace(' The seismic requirement, where applicable, is raised as shown.','').replace('；适用时提高图示设防要求。','。')
    if level!='L3':raise ValueError('Unknown commission level')
    if STATIC_NEW[language] in text:return text
    if STATIC_OLD[language] in text:
        if text.count(STATIC_OLD[language])!=1:raise ValueError('Repeated static task domain')
        return text.replace(STATIC_OLD[language],STATIC_NEW[language])
    if MASS_NEW[language] not in text:
        if text.count(MASS_OLD[language])!=1:raise ValueError('Unrecognized dynamic mass domain')
        text=text.replace(MASS_OLD[language],MASS_NEW[language])
    modal='mode shapes' in text if language=='en' else '振型' in text
    if modal and MODAL_NOTE[language] not in text:text+='\n'+MODAL_NOTE[language]+'\n'
    return text
