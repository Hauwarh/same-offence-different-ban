import json,glob,os
# curated prefixes (filename stems). Selection: recognisable PL/EFL/WSL cases, grouped so the same FA rule recurs with different sanctions.
SEL = {
 'E3 - Improper Conduct (incl. language/behaviour, technical area, media comments)': [
  'the-fa-v-cristiano-ronaldo---17-november-2022','the-fa-v-cristian-romero---9-january-2026','the-fa-v-jurgen-klopp--15-may-2023','the-fa-v-jurgen-klopp---26-october-2022','the-fa-v-jurgen-klopp---appeal-board---11-november-2022',
  'the-fa-v-virgil-van-dijk---8-september-2023-updated','the-fa-v-reece-james---3-october-2023','the-fa-v-pedro-neto---12-march-2026','the-fa-v-matheus-cunha---redacted','the-fa-v-matheus-cunha---26-march-2025',
  'the-fa-v-harry-maguire','the-fa-v-jhon-duran---8-january-2025','the-fa-v-jack-stephens','the-fa-v-rodri','the-fa-v-marco-silva---29-january-2024','the-fa-v-evangelos-marinakis---17-october-2024',
  'the-fa-v-frank-lampard---30-may-2022','the-fa-v-thomas-tuchel---31-august-2022','the-fa-v-antonio-conte-thomas-tuchel-24-08-2022','the-fa-v-jesse-marsch---12-september-2022','the-fa-v-roberto-de-zerbi---2-march-2023',
  'the-fa-v-gary-oneil-30-april-2024','the-fa-v-nuno-espirito-santo-and-neco-williams---22-august-2024','the-fa-v-nuno-esprito-santo-and-morgan-gibbs-white---17-october-2024',
  'the-fa-v-nottingham-forest-fc-liability-updated','the-fa-v-nottingham-forest-fc-sanction-updated','nottingham-forest-fc-v-the-fa---appeal-board---27-february-2025',
  'the-fa-v-west-ham-united-fc-and-mohammed-kudus','the-fa-v-richarlison-de-andrade---4-july-2022','the-fa-v-vincent-kompany---10-april-2024','the-fa-v-paul-heckingbottom---13-february-2025','the-fa-v-paul-heckingbottom---28-february-2023',
  'the-fa-v-chris-wilder--written-reasons--2025-','the-fa-v-chris-wilder---20-february-2024','the-fa-v-igor-tudor---2-april-2026','the-fa-v-alvaro-arbeloa','the-fa-v-tonda-eckert','the-fa-v-jayson-molumby---13-august-2024',
  'the-fa-v-hannibal-mejbri---5-december-2025','the-fa-v-darren-fletcher---4-november-2024','the-fa-v-kerstin-casparij---8-april-2024','the-fa-v-everton-fc-liverpool-fc-arne-slot-sipke-hulshoff-25-february-2025',
  'the-fa-v-ralph-hasenhuttl---22-october-2021','the-fa-v-steve-cooper---1-november-2022','the-fa-v-jefferson-lerma---9-december-2021','the-fa-v-joseph-barton---16-may-2023','the-fa-v-richie-wellens---2-february-2024','the-fa-v-richie-wellens---4-september-2023',
  'the-fa-v-daniel-hodges-and-john-achterberg---13-september-2022','the-fa-v-angus-gunn','the-fa-v-vitor-pereira-misconduct-charge-written-reasons-231025','the-fa-v-scott-parker---26-march-2025','the-fa-v-liam-rosenior---18-december-2023',
  'the-fa-v-john-eustace---27-january-2025-redacted','the-fa-v-john-eustace---8-may-2024','the-fa-v-john-eustace---14-april-2022','the-fa-v-matt-hobbs---9-november-2023','the-fa-v-matt-hobbs---31-october-2024',
 ],
 'E3 abusive/insulting words and gestures; threatening; successful deception': [
  'the-fa-v-femi-seriki---written-reasons--2026-','the-fa-v-paul-heckingbottom-misconduct-charge-written-reasons-161225amended','the-fa-v-krystian-bielik---written-reasons--2026-','the-fa-v-eveliina-summanen---20-february-2023','the-fa-v-lukas-jutkiewicz---25-august-2022','the-fa-v-aune-heggebo---20-august-2026',
 ],
 'E3(2) - Improper Conduct aggravated breach': [
  'the-fa-v-rodrigo-bentancur---redacted','rodrigo-bentancur-v-the-fa-appeal-board-written-reasons-181224','the-fa-v-david-coote','the-fa-v-milutin-osmajic-written-reasons-2025','the-fa-v-jack-simpson---1-november-2023','the-fa-v-jonson-clarke-harris---23-september-2021',
  'the-fa-v-dean-brennan---19-february-2026','the-fa-v-jack-fletcher---3-february-2026','the-fa-v-chris-donnell---11-april-2025','the-fa-v-sam-finley---22-april-2025','the-fa-v-marc-bola---3rd-november-2021','the-fa-v-dion-charles---6-april-2022',
  'the-fa-v-aaron-amadi-holloway---9-june-2025','the-fa-v-louis-storey','the-fa-v-stanley-ashbee---3-february-2026','the-fa-v-emmanuel-monthe--15-december-2021','the-fa-v-joseph-barton---appeal-board---6-june-2023','the-fa-v-john-yems---9-january-2023---sanction','the-fa-v-chris-maguire---2-april-2024',
 ],
 'Violent conduct (E3 violent conduct + red-card violent conduct claims)': [
  'the-fa-v-ched-evans---9-february-2023','the-fa-v-moussa-sissoko---31-october-2024','the-fa-v-sam-morsy---25-january-2022','the-fa-v-gary-madine---2-september-2022','the-fa-v-jack-diamond---24-april-2025',
  'claim-of-wrongful-dismissal-and-clearly-excessive---lisandro-martnez','claim-of-wrongful-dismissal-and-clearly-excessive---reece-james','claim-of-wrongful-dismissal-and-clearly-excessive---michael-keane','claim-of-wrongful-dismissal-and-clearly-excessive---max-dowman',
  'IDRISSA','the-fa-v-douglas-luiz---21-october-2022','claim-of-wrongful-dismissal---fabian-schar---23-august-2024','claim-of-wrongful-dismissal---ella-toone','claim-of-wrongful-dismissal-and-clearly-excessive---jhon-duran',
  'claim-of-wrongful-dismissal-and-clearly-excessive---daniel-ballard','claim-of-wrongful-dismissal-and-clearly-excessive---kenneth-mclean---21-october-2022','the-fa-v-kenny-mclean---10-december-2024','the-fa-v-fulham-fc-marco-da-silva-and-aleksandar-mitrovic-6-april-2023','the-fa-v-marco-da-silva-and-aleksandar-mitrovic---appeal-board---21-april-2023',
 ],
 'E20 - mass confrontation / failure to control players and officials': [
  'the-fa-v-arsenal-fc---11-february-2025-update','the-fa-v-arsenal-fc-and-manchester-city-fc---24-february-2023','the-fa-v-aston-villa-and-brentford-fc---3-january-2024','the-fa-v-aston-villa-fc-and-tottenham-hotspur-fc','the-fa-v-chelsea-fc-written-reasons-jan-2026','the-fa-v-chelsea-fc---14-january-2025',
  'the-fa-v-chelsea-fc-and-nottingham-forest-fc','the-fa-v-chelsea-fc-and-west-ham-united-fc','the-fa-v-manchester-city-fc---15-december-2023','the-fa-v-manchester-united-fc---7-november-2022','the-fa-v-manchester-united-fc---2-november-2022','the-fa-v-manchester-united-fc---6-april-2023',
  'the-fa-v-manchester-united-and-crystal-palace-fc---23-february-2023','the-fa-v-everton-fc-and-liverpool-fc---22-february-2023','the-fa-v-everton-fc-and-leeds-united-fc---2-march-2023','the-fa-v-liverpool-fc---13-april-2023','the-fa-v-nottingham-forest-fc---18-november-2022','the-fa-v-nottingham-forest-fc---19-april-2023',
  'the-fa-v-wolverhampton-wanderers---30-march-2023','the-fa-v-tottenham-hotspur-fc-and-arsenal-fc---7-november-2022','the-fa-v-fulham-fc---24-january-2023','the-fa-v-west-ham-united-fc---27-october-2022','the-fa-v-aston-villa-women-fc---22-march-2023','the-fa-v-crystal-palace-fc---7-november-2022',
 ],
 'E21 - failure to ensure supporters conducted themselves in an orderly fashion': [
  'the-fa-v-everton-fc---22-september-2022-updated','the-fa-v-manchester-city-fc---6-october-2022','the-fa-v-leeds-united-fc---10-august-2023','the-fa-v-wolverhampton-wanderers-fc---22-june-2023','the-fa-v-cardiff-city-fc-updated','the-fa-v-chelsea-fc---10-january-2026','the-fa-v-west-ham-united-fc---14-may-2025','the-fa-v-nottingham-forest-fc---3-may-2023-final','the-fa-v-crystal-palace-fc','the-fa-v-aston-villa-women',
 ],
 'E8 / integrity - betting and related': [
  'the-fa-v-ivan-toney---23-may-2023','the-fa-v-sandro-tonali---2024','the-fa-v-harry-toffolo---14-september-2023','the-fa-v-lucas-paqueta---sanction-and-costs-decision','the-fa-v-neil-danns','the-fa-v-andrii-yarmolenko---16-march-2022','the-fa-v-alex-faux---12-november-2026',
 ],
}
allstems=[os.path.basename(p)[:-4] for p in glob.glob('data/extracted/*.txt')]
out={}; missing=[]; used=set()
for cat,prefs in SEL.items():
    for p in prefs:
        if p=='IDRISSA':
            hits=[s for s in allstems if 'gueye' in s.lower()]
        elif p=='the-fa-v-aston-villa-women':
            hits=[s for s in allstems if s.startswith(p)]
        else:
            hits=[s for s in allstems if s==p or s.startswith(p)]
        if p=='the-fa-v-crystal-palace-fc': hits=[s for s in hits if s==p]
        if not hits: missing.append(p); continue
        for h in hits:
            if h in used: continue
            used.add(h); out[h]=cat
print('missing',missing)
tot=0
from collections import Counter
c=Counter()
for h,cat in out.items():
    n=len(open('data/extracted/'+h+'.txt',errors='ignore').read()); tot+=n; c[cat]+=1
print(len(out),'pdfs chars',tot,'tokens',tot//4); print(c)
json.dump(out,open('data/index/corpus_selection.json','w'),indent=1)
