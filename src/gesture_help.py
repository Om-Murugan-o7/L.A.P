"""Read-only guide to the registered Hyprland swipes and hypr-bubble."""
import re

THREE='Three fingers. Left goes to the next workspace, right to the previous. Down minimizes one window. Up restores one or expands the group.'
FOUR='Four fingers. Down minimizes everything except the focused window across workspaces. Hold down to include it. Up restores all to their original workspaces.'
SUMMARY=THREE+' '+FOUR
HOLD='Hold the swipe for 0.55 seconds. With three fingers, left or right repeats every 0.4 seconds, down minimizes this workspace and up restores all. Four down minimizes everything. Four up restores all.'
RESTORE='Swipe up with four fingers to restore all bubbles to their original workspaces.'
def answer(q):
    q=q.replace('touch pad','touchpad').replace('trackpad','touchpad').replace('minimise','minimize')
    f=re.search(r'\b(3|4|three|four) *(?:fingers?|swipes?)\b',q)
    if not f and not re.search(r'\b(?:gestures?|swipes?|swiping|touchpad)\b',q):return
    if re.search(r'\b(?:tap|pinch|scroll|two|2|five|5)\b',q):
        return 'My custom gesture list covers three and four finger swipes only.'
    four=f and f[1] in ('four','4')
    held=bool(re.search(r'\b(?:hold|holding|held)\b',q))
    d=re.search(r'\b(left|right|up|down)\b',q)
    if d:
        direction=d[1]
        if direction in ('left','right'):
            if four:return 'There is no custom four finger horizontal swipe. Use three fingers.'
            detail='go to the next workspace number, creating it if needed' if direction=='left' else 'go back one workspace, wrapping from one to the last'
            return f'Swipe {direction} with three fingers to {detail}. Hold to repeat.'
        if direction=='up':
            if four or held:return RESTORE if four else 'Hold a three finger swipe up to restore all bubbles to their original workspaces.'
            return 'Swipe up with three fingers to restore a single bubble or expand a group. '+('' if f else RESTORE)
        if four:return 'Swipe down and hold with four fingers to minimize all windows across workspaces.' if held else FOUR.split(' Up restores')[0]
        if held:return 'Swipe down and hold with three fingers to minimize all windows on this workspace.'
        return 'Swipe down with three fingers to minimize the focused window.'+('' if f else ' Four fingers keeps only the focused window visible.')
    if 'restore' in q:return RESTORE if 'all' in q else 'Swipe up with three fingers to restore one bubble or expand a group.'
    if 'minimiz' in q or 'hide' in q:
        if 'other' in q:return FOUR
        if 'current workspace' in q or 'this workspace' in q or 'minimize workspace' in q:return answer('three finger down hold')
        return answer('four finger down hold' if 'all' in q or 'everything' in q else 'three finger down')
    if 'workspace' in q:return 'Swipe left with three fingers for the next workspace, right for the previous. Hold to repeat.'
    if held:return HOLD
    if f:return FOUR if four else THREE+' Hold down to minimize this workspace, or hold up to restore all.'
    if re.fullmatch(r'(?:(?:list|show|tell me|what are|what s|what is|my|all|the|available|custom|touchpad|your) )*(?:touchpad|gestures?|swipes?)(?: help| list| on my laptop)?',q):return SUMMARY
