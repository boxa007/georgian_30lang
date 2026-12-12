"""Split v22 prompts into two editable texts: STRUCTURE (what goes into plan) and WRITER (everything else), with human tokens."""
import json,sys
sys.path.insert(0,'/home/user/ops')
import luna6_prompts as L, round2
TOK_LANG='{{ЯЗЫК}}'; TOK_CAT='{{CTA_КАТЕГОРИЯ}}'; TOK_CTA='{{CTA_ТЕКСТ}}'
def split(orig_system_value):
    s=orig_system_value
    assert s.startswith('=')
    s=s[1:]
    assert s.count("{{ $('Edit Fields4').first().json.lang }}")==2
    s=s.replace("{{ $('Edit Fields4').first().json.lang }}",TOK_LANG)
    assert s.count("{{ $('Select CTA Variant1').first().json.cta_seed_category }}")>=1
    s=s.replace("{{ $('Select CTA Variant1').first().json.cta_seed_category }}",TOK_CAT).replace("{{ $('Select CTA Variant1').first().json.cta_seed_text }}",TOK_CTA)
    assert '{{' not in s.replace(TOK_LANG,'').replace(TOK_CAT,'').replace(TOK_CTA,''), 'unknown placeholders in base'
    add=L.ADD_V22
    pieces=[round2.PLAN_FIELD,L.REAL_PLAN,L.EVENTS,L.CRAFT3.split('КРЮЧКИ И ФИНАЛ:')[0],L.CRAFT4,L.GRID,L.VOICE_PASS]
    struct=[]; rest=add
    for p in pieces:
        assert rest.count(p)==1,(p[:60],rest.count(p))
        rest=rest.replace(p,'',1); struct.append(p)
    writer=(s+rest).strip()
    structure='\n'.join(x.strip('\n') if False else x for x in struct).strip()
    return writer,structure
