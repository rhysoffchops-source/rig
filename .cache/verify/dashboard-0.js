
const API=__API_BASE__;
const $=id=>document.getElementById(id);
let characters=[],selected=null,scenarios=[],albums=[],lastCompletedJob=null;
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
async function request(path,options={}){
 const response=await fetch(API+path,options);
 const type=response.headers.get('content-type')||'';
 const body=type.includes('application/json')?await response.json():await response.text();
 if(!response.ok)throw new Error(body.detail||body.error||response.statusText);
 return body;
}
function jsonOptions(value){return {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(value)}}
function formObject(form){return Object.fromEntries(new FormData(form).entries())}

function thumbArt(title,kind='editorial',index=0){
 const palettes=[['#24151d','#8e5c67','#e8b99c','#c89b64'],['#151d2b','#54738c','#e9c4a0','#b68a73'],['#292019','#9b704d','#f0c9a6','#a85e60'],['#1b2020','#5b8178','#e7c6a7','#c49b58'],['#241b2d','#78628d','#efc5ae','#c27d8b'],['#1c2028','#687a91','#e8c5a6','#b69a76']];
 const c=palettes[index%palettes.length],safe=String(title||'Atelier').replace(/[&<>"']/g,' ').slice(0,30);
 const scene=kind==='studio'?'<rect x="20" y="18" width="130" height="160" rx="4" fill="none" stroke="'+c[3]+'" stroke-opacity=".35"/><path d="M20 150H150M85 18V178" stroke="'+c[3]+'" stroke-opacity=".18"/>':kind==='travel'?'<path d="M0 140L55 70 95 120 150 45 180 140V190H0Z" fill="'+c[1]+'" opacity=".55"/><circle cx="145" cy="36" r="18" fill="'+c[2]+'" opacity=".8"/>':kind==='fashion'?'<path d="M0 155L45 80 70 115 110 40 180 155" fill="none" stroke="'+c[3]+'" stroke-width="3" opacity=".65"/><path d="M18 20V180M162 20V180" stroke="'+c[2]+'" stroke-opacity=".18"/>':kind==='fitness'?'<path d="M22 150H158M42 145V72M138 145V72M28 80H152" stroke="'+c[3]+'" stroke-width="4" opacity=".55"/>':kind==='evening'?'<circle cx="35" cy="40" r="22" fill="'+c[3]+'" opacity=".35"/><circle cx="150" cy="55" r="30" fill="'+c[2]+'" opacity=".2"/><path d="M0 150Q90 115 180 150V190H0Z" fill="#09080a" opacity=".55"/>':kind==='anime'?'<path d="M0 125L45 45 85 115 130 25 180 125" fill="none" stroke="'+c[3]+'" stroke-width="5" opacity=".7"/><circle cx="145" cy="32" r="14" fill="'+c[2]+'"/>':'<rect x="18" y="20" width="144" height="150" rx="5" fill="none" stroke="'+c[3]+'" stroke-opacity=".24"/><path d="M0 145Q90 115 180 145V190H0Z" fill="#09080a" opacity=".45"/>';
 const svg='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 180 190"><defs><linearGradient id="g" x2="1" y2="1"><stop stop-color="'+c[0]+'"/><stop offset="1" stop-color="'+c[1]+'"/></linearGradient><radialGradient id="r"><stop stop-color="'+c[2]+'" stop-opacity=".45"/><stop offset="1" stop-color="'+c[0]+'" stop-opacity="0"/></radialGradient></defs><rect width="180" height="190" fill="url(#g)"/><rect width="180" height="190" fill="url(#r)"/>'+scene+'<ellipse cx="91" cy="177" rx="48" ry="8" fill="#050405" opacity=".55"/><path d="M70 87Q68 73 79 65Q91 57 103 66Q113 75 107 91L115 112Q132 121 137 151L143 174H38L45 149Q49 122 67 113Z" fill="'+c[3]+'"/><path d="M76 65Q73 45 90 40Q109 42 110 64L105 78Q91 88 77 77Z" fill="'+c[2]+'"/><path d="M76 61Q72 39 91 34Q112 39 112 62Q105 52 96 50Q85 54 76 61Z" fill="#24191b"/><path d="M66 112Q90 128 115 112L128 174H52Z" fill="'+c[1]+'"/><path d="M82 89L90 102 98 89" fill="none" stroke="'+c[2]+'" stroke-width="2" opacity=".7"/><rect x="8" y="8" width="164" height="174" rx="5" fill="none" stroke="#fff" stroke-opacity=".12"/><text x="12" y="176" fill="#fff" fill-opacity=".78" font-family="Arial,sans-serif" font-size="7" letter-spacing="1">'+safe.toUpperCase()+'</text></svg>';
 return 'data:image/svg+xml;charset=UTF-8,'+encodeURIComponent(svg);
}

const CATEGORY_DATA=[
['Anal','Confident adult fitness and editorial styling with strong visual composition.'],['Asian','Contemporary adult fashion concepts with individual styling and varied identities.'],['BBW','Plus-size adult fashion, portraiture and confident body-positive styling.'],['Big Ass','Curvy adult model concepts with varied silhouettes and fashion direction.'],['Big Dick','Adult male character concepts with distinctive faces and confident presentation.'],['Big Tits','Voluptuous adult fashion and glamour concepts with varied styling.'],['Black','Black adult character concepts spanning contemporary fashion, beauty and editorial styling.'],['Blonde','Blonde adult character concepts with varied hair tones, facial identities and fashion direction.'],['Cheating','Adult relationship-drama characters for fictional, non-explicit storytelling.'],['Compilation','Anthology collection of distinct adult creator personas and editorial scenes.'],['Cosplay','Adult cosplay creators with original costume concepts and convention scenes.'],['Creampie','Adult romance and couple-storytelling concepts kept non-explicit.'],['Double Penetration','Adult ensemble-cast concepts for non-explicit cinematic composition.'],['Feet','Adult fashion and beauty concepts featuring footwear and product-editorial framing.'],['Gangbang','Adult ensemble-cast concepts for non-explicit group portraiture.'],['Gloryhole','Adult fashion and mystery concepts using graphic set design and silhouettes.'],['Japanese','Japanese adult character concepts with contemporary fashion and individual details.'],['Latina','Latina adult character concepts with varied backgrounds, styling and personalities.'],['Lesbian','Adult women and couples with varied identities and non-explicit relationship storytelling.'],['Bi','Bisexual adult character concepts with varied identities, confident presentation and non-explicit romance or lifestyle storytelling.'],['Massage','Adult wellness and spa creator concepts with calm environments and relaxed poses.'],['MILF','Mature adult women with confident, sophisticated fashion and lifestyle identities.'],['Moms','Mature adult women portrayed as independent characters with careers and interests.'],['Natural Boobs','Natural, body-positive adult beauty and fashion concepts with understated styling.'],['Pinay','Filipina adult character concepts with contemporary fashion and individually defined personalities.'],['Public Sex','Urban adult nightlife and street-fashion concepts in public-location editorial settings, without sexual activity.'],['Redhead','Red-haired adult character concepts with varied copper, auburn and ginger tones.'],['Rough Sex','Edgy adult fashion concepts using dramatic lighting and non-explicit visual storytelling.'],['Sneaky','Mystery-led adult stories with candid, consensual editorial moments.'],['Sports','Athletic adult creator concepts with sport-specific wardrobe and training environments.'],['Squirt','Adult water-themed beauty and fashion concepts using rain, poolside and splash photography.'],['Step Fantasy','Non-familial adult role-play styling only; no family relationship or family-role sexualisation.'],['Threesome','Adult trio and ensemble concepts for non-explicit group portraiture.'],['Trans','Trans adult character concepts with varied identities and respectful presentation.'],['Uniforms','Adult uniform-inspired fashion concepts across professional and costume-editorial styling.'],['Yoga','Adult wellness and yoga creator concepts with varied poses and activewear.']
].map(([name,description])=>({name,description}));
const CATEGORY_VARIANTS=[
{name:'Signature Muse',label:'SIGNATURE',style:'ultra_realistic',look:'A distinctive lead identity with polished natural features, a memorable face, balanced proportions and signature wardrobe styling.',personality:'Self-assured, expressive and warm; communicates through natural gestures and confident presence.',scene:'A refined signature portrait in a carefully art-directed studio.'},
{name:'Editorial Muse',label:'EDITORIAL',style:'cinematic_realism',look:'A clearly different facial identity, contrasting hair and styling, a fashion-forward silhouette and refined editorial details.',personality:'Composed, observant and charismatic; expressive without exaggerated mannerisms.',scene:'A fashion-led environmental portrait with a deliberate pose and cinematic composition.'},
{name:'Alternative Muse',label:'ALTERNATIVE',style:'anime',look:'A third unmistakably distinct identity with an individual face shape, experimental styling, expressive details and a separate visual signature.',personality:'Independent, inventive and playful; has a recognisable personal style and movement language.',scene:'A creative location scene with expressive body language and a distinctive visual mood.'}
];
const CATEGORY_IDENTITY={
'Anal':'Adult fitness and editorial model with an athletic silhouette and confident presence.','Asian':'Asian adult woman with individually defined features, contemporary styling and personal identity.','BBW':'Plus-size adult woman with confident body-positive styling and a distinctive fashion silhouette.','Big Ass':'Curvy adult woman with a pronounced lower-body silhouette and tailored fashion styling.','Big Dick':'Adult man with a distinctive face, confident presentation and individual wardrobe identity.','Big Tits':'Voluptuous adult woman with a distinctive face, confident styling and a varied fashion silhouette.','Black':'Black adult woman with individually defined features, contemporary styling and a distinctive personal identity.','Blonde':'Blonde adult woman with a defined blonde hair tone, distinctive face and individual fashion styling.','Cheating':'Adult relationship-drama character with a defined partner dynamic and independent identity.','Compilation':'Original adult creator persona designed as part of a varied anthology cast.','Cosplay':'Adult cosplayer with original costume styling, a recognisable face and imaginative character design.','Creampie':'Adult romantic-story character with an individual identity and non-explicit couple-story direction.','Double Penetration':'Adult ensemble-cast character with individual styling for non-explicit group storytelling.','Feet':'Adult fashion creator with footwear-focused styling and polished editorial presentation.','Gangbang':'Adult ensemble-cast character with distinct styling for non-explicit group portraiture.','Gloryhole':'Adult mystery-fashion character using graphic styling, silhouette and non-explicit visual framing.','Japanese':'Japanese adult woman with contemporary personal styling and individually defined features.','Latina':'Latina adult woman with an individually defined background, face, hair and fashion identity.','Lesbian':'Adult woman character in lesbian romance and relationship storytelling, with an independent identity.','Bi':'Bisexual adult character with a distinct identity and confident, expressive personal style.','Massage':'Adult wellness professional with a calm presence, professional wardrobe and relaxed styling.','MILF':'Mature adult woman, age 35 or older, with sophisticated styling and an independent identity.','Moms':'Mature adult woman character with an independent career, interests and everyday personal style.','Natural Boobs':'Adult woman with natural body proportions and understated, body-positive fashion styling.','Pinay':'Filipina adult woman with contemporary styling and individually defined personality and features.','Public Sex':'Adult nightlife-fashion character for urban location editorials, with no sexual activity depicted.','Redhead':'Adult woman with distinctive copper, auburn or ginger hair colour and individual styling.','Rough Sex':'Adult character with assertive fashion styling and dramatic, non-explicit visual storytelling.','Sneaky':'Adult mystery-story character in consensual, secretive fictional drama and candid editorial scenes.','Sports':'Adult athlete with sport-specific wardrobe, dynamic body language and a distinct personal identity.','Squirt':'Adult water-fashion model for rain, poolside and splash-themed beauty editorials.','Step Fantasy':'Adult role-play performer in a non-familial scenario; no family relationship or family-role sexualisation.','Threesome':'Adult trio-cast character for non-explicit ensemble portraiture and relationship storytelling.','Trans':'Trans adult character with individually defined gender presentation, personal style and identity.','Uniforms':'Adult fashion model with professional uniform-inspired styling and a distinct character identity.','Yoga':'Adult yoga and wellness instructor with an athletic silhouette and mindful, expressive movement.'
};
let activeCategory='Anal',categoryView='all';
const POPULAR_CATEGORIES=['Anal','Black','MILF','Lesbian','Squirt','Threesome','BBW','Cheating','Creampie','Compilation','Moms'];
const SCENE_PRESETS={
studio:{title:'Signature studio portrait',description:'A polished character portrait that clearly establishes the adult persona and visual identity.',setting:'Minimalist photography studio with warm neutral backdrop',outfit:'Category-appropriate editorial wardrobe with refined details',pose:'Three-quarter standing pose, relaxed shoulders, one hand resting naturally at the waist',expression:'Calm direct gaze with a subtle confident expression',camera:'Medium portrait, 85mm lens, eye-level framing',lighting:'Large softbox key light with gentle fill and subtle hair light',video_motion:'Slow natural head turn and gentle camera push-in'},
lifestyle:{title:'Candid lifestyle moment',description:'A natural, character-led lifestyle scene with believable movement and environmental detail.',setting:'Sunlit modern apartment or independent cafe',outfit:'Contemporary casual outfit with layered textures',pose:'Seated at a table or walking through the environment, candid posture',expression:'Relaxed smile and attentive off-camera gaze',camera:'Environmental portrait, 50mm lens, medium-wide framing',lighting:'Soft window daylight with realistic ambient shadows',video_motion:'Natural walking movement with a subtle handheld camera follow'},
fashion:{title:'Fashion campaign frame',description:'A high-end fashion campaign image with a strong silhouette and considered styling.',setting:'Architectural gallery with sculptural lines',outfit:'Tailored statement look with coordinated accessories',pose:'Full-length editorial stance with a gentle weight shift and deliberate hand placement',expression:'Poised, self-assured expression',camera:'Full-length fashion frame, 70mm lens, slightly low camera angle',lighting:'Directional key light with controlled contrast and clean highlights',video_motion:'Slow turn into a composed campaign pose with smooth camera orbit'},
motion:{title:'Movement and silhouette study',description:'A full-body visual study that preserves the character identity through natural movement.',setting:'Open studio with a seamless charcoal backdrop',outfit:'Fitted athletic or movement-ready editorial wardrobe',pose:'Walking step transitioning into a relaxed three-quarter turn',expression:'Focused, natural expression',camera:'Full-body frame, 35mm lens, camera at waist height',lighting:'Soft key with clean rim light defining the silhouette',video_motion:'One measured step, gentle turn and natural settling movement'},
travel:{title:'Travel editorial',description:'A location-based editorial scene that gives the character a distinct environment and story.',setting:'Coastal promenade or old-city street at golden hour',outfit:'Travel-ready layered outfit with practical accessories',pose:'Standing near a location detail, looking across the scene',expression:'Curious, relaxed expression',camera:'Environmental wide portrait, 35mm lens',lighting:'Golden-hour sunlight with soft reflected fill',video_motion:'Gentle wind movement and slow camera pan across the location'},
fitness:{title:'Active portrait',description:'An energetic but natural sports and wellness portrait with clear body language.',setting:'Modern training studio or outdoor court',outfit:'Technical activewear and understated sports accessories',pose:'Athletic ready stance transitioning into a relaxed recovery pose',expression:'Focused and upbeat',camera:'Full-body action portrait, 50mm lens, fast-shutter look',lighting:'Crisp directional daylight with balanced shadows',video_motion:'Controlled warm-up movement and a small camera track'},
evening:{title:'Evening character scene',description:'A sophisticated evening portrait with atmospheric light and an understated narrative.',setting:'Elegant lounge with warm practical lights',outfit:'Refined evening wardrobe with subtle accessories',pose:'Seated three-quarter pose with relaxed posture and hands naturally placed',expression:'Composed, thoughtful gaze',camera:'Medium portrait, 85mm lens, shallow depth of field',lighting:'Warm practical lights with soft cinematic fill',video_motion:'Subtle glance toward camera and gentle camera drift'},
anime:{title:'Anime key art',description:'A stylised character illustration that preserves the persona’s recognisable visual anchors.',setting:'Stylised city rooftop at twilight',outfit:'Original fashion design with graphic silhouette and coordinated accents',pose:'Expressive three-quarter pose with dynamic but readable body language',expression:'Confident expressive gaze',camera:'Medium-wide anime key-art composition',lighting:'Graphic rim lighting with controlled colour contrast',video_motion:'Hair and clothing move gently as the camera makes a slow animated push-in'}
};
function categoryTemplate(category,variant){
 const entry=CATEGORY_DATA.find(x=>x.name===category),identity=CATEGORY_IDENTITY[category]||'Fictional adult character with an individually defined appearance and personal identity.',isMale=category==='Big Dick',ensemble=['Compilation','Double Penetration','Gangbang','Threesome'].includes(category);
 return {name:category+' · '+variant.name,age:'25',style:variant.style,category,model:$('batch-model').value,description:entry.description+' '+variant.scene,appearance:identity+' '+variant.look+' Category direction: '+entry.description,personality:variant.personality,backstory:'Original fictional adult creator persona with independent identity, interests and personal history; designed for persistent character continuity.',gender:isMale?'Man':ensemble?'Ensemble':category==='Trans'?'Trans adult character':'Woman',trigger_token:'',tags:[category,variant.label.toLowerCase(),'fictional-adult',variant.style]};
}
function renderCategoryBrowser(filter=''){
 const chips=$('category-chips'),cards=$('category-cards'),query=filter.trim().toLowerCase();
 const matches=CATEGORY_DATA.filter(c=>!query||c.name.toLowerCase().includes(query)||c.description.toLowerCase().includes(query));
 const visible=categoryView==='popular'?matches.filter(c=>POPULAR_CATEGORIES.includes(c.name)):matches;chips.innerHTML='';
 for(const [label,view] of [['Popular','popular'],['All categories','all']]){const b=document.createElement('button');b.type='button';b.className='category-chip'+(categoryView===view?' active':'');b.textContent=label;b.onclick=()=>{categoryView=view;const pool=view==='popular'?POPULAR_CATEGORIES:CATEGORY_DATA.map(c=>c.name);if(!pool.includes(activeCategory))activeCategory=pool[0];renderCategoryBrowser($('category-search').value)};chips.append(b);}
 visible.forEach(c=>{const b=document.createElement('button');b.type='button';b.className='category-chip'+(activeCategory===c.name?' active':'');b.textContent=c.name;b.onclick=()=>{activeCategory=c.name;renderCategoryBrowser($('category-search').value)};chips.append(b);});
 let category=CATEGORY_DATA.find(c=>c.name===activeCategory);if(!category||!visible.some(c=>c.name===activeCategory)){category=visible[0];if(category)activeCategory=category.name;}
 $('active-category-title').textContent=category?category.name:'No categories found';$('category-kicker').textContent='CATEGORY COLLECTION';$('category-count').textContent=visible.length+' categories · 3 character concepts each';cards.innerHTML='';
 if(!category){cards.innerHTML='<div class="empty-note">No categories match that search.</div>';return;}
 CATEGORY_VARIANTS.forEach((v,index)=>{const card=document.createElement('article');card.className='category-card';card.innerHTML='<span class="card-index">CONCEPT 0'+(index+1)+' / '+v.label+'</span><h4>'+category.name+' · '+v.name+'</h4><span class="card-style">'+v.style.replaceAll('_',' ')+'</span><p>'+category.description+' '+v.look+'</p><button class="btn secondary small" type="button">Create this profile ↗</button>';const art=document.createElement('img');art.className='category-thumb';art.src=thumbArt(category.name+' '+v.name,'editorial',CATEGORY_DATA.findIndex(x=>x.name===category.name)+index);art.alt=category.name+' '+v.name+' generic category thumbnail';art.loading='lazy';card.prepend(art);card.querySelector('button').onclick=()=>createCategoryProfiles(category.name,[index]);cards.append(card);});
}
async function createCategoryProfiles(category,indexes=[0,1,2]){
 const button=$('create-category-set');button.disabled=true;const created=[];$('category-status').textContent='Creating '+indexes.length+' persistent adult profile(s) in '+category+'…';
 try{for(const index of indexes){const c=await request('/',jsonOptions(categoryTemplate(category,CATEGORY_VARIANTS[index])));created.push(c);$('category-status').textContent='Saved '+created.length+' of '+indexes.length+': '+c.name;
  for(const key of ['studio','lifestyle','motion']){const preset=SCENE_PRESETS[key];await request('/'+encodeURIComponent(c.id)+'/scenarios',jsonOptions({...preset,aspect_ratio:'4:5'}));}}
  await loadCharacters();if(created.length){setSelected(created[0]);$('category-status').textContent='Complete: '+created.length+' profile(s) saved in '+category+'. Each has 3 starter scenes; '+created.length*3+' scenes created.';}
 }catch(error){await loadCharacters();$('category-status').textContent='Stopped after '+created.length+' completed profile(s): '+error.message;}
 finally{button.disabled=false;}
}
$('category-search').addEventListener('input',e=>renderCategoryBrowser(e.target.value));$('create-category-set').addEventListener('click',()=>createCategoryProfiles(activeCategory,[0,1,2]));
function applyScenePreset(key){const preset=SCENE_PRESETS[key],form=$('scenario-form');for(const [name,value] of Object.entries(preset)){const field=form.elements.namedItem(name);if(field)field.value=value;}document.querySelectorAll('.scene-preset').forEach(b=>b.classList.toggle('active',b.dataset.preset===key));$('scenario-status').textContent='Loaded '+preset.title+'. Review or edit the fields, then save it to the selected character.';form.scrollIntoView({behavior:'smooth',block:'center'});}
document.querySelectorAll('.scene-preset').forEach((b,index)=>{const title=b.querySelector('b')?.textContent||'Scene';const art=document.createElement('img');art.src=thumbArt(title,b.dataset.preset,index);art.alt=title+' scenario thumbnail';art.loading='lazy';b.prepend(art);b.addEventListener('click',()=>applyScenePreset(b.dataset.preset));});
function setSelected(c){
 selected=c;
 $('selected').innerHTML='<b>'+esc(c.name)+'</b><small>'+esc(c.category||'General')+' · '+esc(c.style)+' · '+esc(c.age)+' · '+esc(c.id)+'</small><p>'+esc(c.appearance||c.description||'')+'</p><small>Trigger: '+esc(c.trigger_token)+'</small>';
 $('upload-identity').disabled=false;$('upload-dataset').disabled=false;
 $('save-scenario').disabled=false;$('generate-button').disabled=false;
 $('base').value=c.model&&['lustify','biglust','pony','chroma'].includes(c.model)?c.model:'lustify';
 loadScenarios();
}
async function loadCharacters(){
 const result=await request('/');
 characters=result.characters||[];
 $('characters').innerHTML='';
 for(const c of characters){
  const d=document.createElement('div');d.className='character'+(selected&&selected.id===c.id?' active':'');
  d.innerHTML='<b>'+esc(c.name)+'</b><small>'+esc(c.category||'General')+' · '+esc(c.style)+' · '+esc(c.age)+' · '+(c.scenarios||[]).length+' scenes</small>';
  d.onclick=()=>setSelected(c);$('characters').append(d);
 }
 if(selected){const fresh=characters.find(c=>c.id===selected.id);if(fresh)setSelected(fresh);else selected=null;}
 $('connection').textContent='API online · '+characters.length+' characters';
}
async function loadScenarios(){
 if(!selected)return;
 const result=await request('/'+encodeURIComponent(selected.id)+'/scenarios');
 scenarios=result.scenarios||[];
 $('scenario-list').innerHTML='';
 $('scenario-select').innerHTML='<option value="">Use character only</option>';
 for(const [index,s] of scenarios.entries()){
  const option=document.createElement('option');option.value=s.id;option.textContent=s.title;$('scenario-select').append(option);
  const d=document.createElement('article');d.className='scenario';
  const art=document.createElement('img');art.className='scenario-thumb';art.src=thumbArt(s.title,'scenario',index);art.alt=s.title+' scenario thumbnail';art.loading='lazy';
  const copy=document.createElement('div');copy.className='scenario-copy';
  const title=document.createElement('b');title.textContent=s.title;
  const description=document.createElement('p');description.textContent=s.description||'';
  const ratio=document.createElement('small');ratio.textContent=s.aspect_ratio||'9:16';
  copy.append(title,description,ratio);d.append(art,copy);$('scenario-list').append(d);
 }
}
async function loadAlbums(preferredId=''){
 const result=await request('/library/albums');albums=result.albums||[];
 const select=$('album-select');const prior=preferredId||select.value;select.innerHTML='';
 for(const album of albums){const option=document.createElement('option');option.value=album.id;option.textContent=album.name+' · '+(album.item_count||0);select.append(option);}
 if(prior&&albums.some(a=>a.id===prior))select.value=prior;
 if(!select.value&&albums.length)select.value=albums[0].id;
 await loadAlbumItems();
}
let albumPreviewItems=[],albumPreviewIndex=0;
function showAlbumPreview(index){
 const item=albumPreviewItems[index];if(!item)return;albumPreviewIndex=index;
 $('album-lightbox-title').textContent=item.character_name||item.name||item.filename||'Album photo';
 $('album-lightbox-image').src=new URL(item.url,API).href;
 $('album-lightbox-image').alt=item.name||item.filename||'Album photo';
 $('album-lightbox-count').textContent=(index+1)+' / '+albumPreviewItems.length;
 $('album-lightbox-prev').disabled=index===0;$('album-lightbox-next').disabled=index===albumPreviewItems.length-1;
 const dialog=$('album-lightbox');if(!dialog.open)dialog.showModal();
}
$('album-lightbox-close').onclick=()=>$('album-lightbox').close();
$('album-lightbox-prev').onclick=()=>showAlbumPreview(albumPreviewIndex-1);
$('album-lightbox-next').onclick=()=>showAlbumPreview(albumPreviewIndex+1);
$('album-lightbox').addEventListener('click',event=>{if(event.target===$('album-lightbox'))$('album-lightbox').close();});
async function loadAlbumItems(){
 const albumId=$('album-select').value,grid=$('album-grid');grid.innerHTML='';albumPreviewItems=[];
 if(!albumId){grid.innerHTML='<div class="album-empty">Create an album to start your collection.</div>';return;}
 try{
  const album=await request('/library/albums/'+encodeURIComponent(albumId));
  const items=Array.isArray(album.items)?album.items:[];albumPreviewItems=items.filter(item=>item.media_type!=='video');
  $('album-status').textContent=album.name+' · '+items.length+' saved items';
  if(!items.length){grid.innerHTML='<div class="album-empty">This album is ready. Save a completed generation here and it will remain in your library.</div>';return;}
  let loaded=0,failed=0;
  for(const item of items){
   const card=document.createElement('article');card.className='album-item';
   const isVideo=item.media_type==='video',media=document.createElement(isVideo?'video':'img');
   media.className='album-thumb';media.src=new URL(item.url,API).href;
   if(isVideo){media.controls=true;media.playsInline=true;media.preload='metadata';}
   else{
    media.alt=item.name||item.filename||'Saved generation';media.loading='lazy';media.decoding='async';
    media.addEventListener('load',()=>{loaded++;$('album-status').textContent=album.name+' · '+items.length+' photos · '+loaded+' thumbnails loaded';},{once:true});
    media.addEventListener('error',()=>{failed++;media.alt='Image failed to load: '+(item.filename||'unknown');media.style.objectFit='contain';media.style.padding='18px';$('album-status').textContent=album.name+' · '+loaded+' loaded · '+failed+' failed';},{once:true});
    media.addEventListener('click',()=>{const previewIndex=albumPreviewItems.indexOf(item);if(previewIndex>=0)showAlbumPreview(previewIndex);});
    media.tabIndex=0;media.addEventListener('keydown',event=>{if(event.key==='Enter'||event.key===' '){event.preventDefault();const previewIndex=albumPreviewItems.indexOf(item);if(previewIndex>=0)showAlbumPreview(previewIndex);}});
   }
   const meta=document.createElement('div');meta.className='album-meta';
   const title=document.createElement('b');title.textContent=item.character_name||item.name||item.filename||'Saved generation';
   const detail=document.createElement('small');detail.textContent=(item.media_type||'image').toUpperCase()+' · '+(item.bytes?Math.round(item.bytes/1024)+' KB':'')+' · '+(item.saved_at?new Date(item.saved_at).toLocaleDateString():'');
   meta.append(title,detail);card.append(media,meta);grid.append(card);
  }
  if(!albumPreviewItems.length)$('album-status').textContent=album.name+' · '+items.length+' saved videos';
 }catch(error){$('album-status').textContent='Library error: '+error.message;grid.innerHTML='<div class="album-empty">'+esc(error.message)+'</div>';}
}
$('album-select').onchange=()=>loadAlbumItems();
$('refresh-albums').onclick=()=>loadAlbums().catch(e=>$('album-status').textContent=e.message);
$('create-album').onclick=async()=>{
 const name=$('album-name').value.trim();if(!name){$('album-status').textContent='Enter a name for the new album.';return;}
 try{const album=await request('/library/albums',jsonOptions({name,description:''}));$('album-name').value='';await loadAlbums(album.id);$('album-status').textContent='Created album: '+album.name;}
 catch(error){$('album-status').textContent='Could not create album: '+error.message;}
};
async function saveCompletedJob(jobId){
 const albumId=$('album-select').value;if(!albumId){$('album-status').textContent='Choose or create an album before saving.';return;}
 try{const result=await request('/library/albums/'+encodeURIComponent(albumId)+'/items',jsonOptions({character_id:selected.id,job_id:jobId}));$('album-status').textContent=result.saved_count+' new item(s) saved · '+result.item_count+' total in album';await loadAlbums(albumId);}
 catch(error){$('album-status').textContent='Save failed: '+error.message;}
}

$('refresh').onclick=()=>renderCategoryBrowser();
loadCharacters().catch(showError);
function showError(e){$('connection').textContent='API error: '+e.message;}
$('create-form').onsubmit=async e=>{
 e.preventDefault();const d=formObject(e.target);
 d.tags=d.tags.split(',').map(x=>x.trim()).filter(Boolean);d.category=d.category.trim()||'General';
 try{
  const c=await request('/',jsonOptions(d));$('create-status').textContent='Created '+c.name+' ('+c.id+')';
  e.target.reset();await loadCharacters();setSelected(c);
 }catch(error){$('create-status').textContent=error.message;}
};
$('build-category').onclick=async()=>{
 const category=$('batch-category').value.trim(),baseName=$('batch-name').value.trim();
 if(!category||!baseName){$('batch-status').textContent='Enter both a category and a set name.';return;}
 const style=$('batch-style').value,model=$('batch-model').value,concept=$('batch-concept').value.trim();
 const profiles=[
  {suffix:'01 · Signature',appearance:'Distinctive signature look, memorable facial features, coherent styling and a recognisable silhouette.',personality:'Confident, expressive and charismatic.'},
  {suffix:'02 · Editorial',appearance:'A contrasting facial identity, different hair and styling choices, refined editorial presence and a clearly distinct silhouette.',personality:'Playful, poised and self-assured.'},
  {suffix:'03 · Alternative',appearance:'A third unmistakably different face, contrasting hair and styling, individual visual details and a separate silhouette.',personality:'Independent, bold and naturally engaging.'}
 ];
 const created=[];$('build-category').disabled=true;$('batch-status').textContent='Creating three persistent '+category+' characters…';
 try{
  for(let i=0;i<profiles.length;i++){
   const p=profiles[i],payload={name:baseName+' '+p.suffix,age:'25',style,category,model,description:concept||('Adult fictional character collection focused on '+category+'.'),appearance:p.appearance+' '+concept,personality:p.personality,backstory:'Original fictional adult persona in the '+category+' collection.',gender:'',trigger_token:'',tags:[category,style,'adult','collection']};
   created.push(await request('/',jsonOptions(payload)));
   $('batch-status').textContent='Created '+created.length+' of 3: '+created.map(x=>x.name).join(', ');
  }
  await loadCharacters();setSelected(created[0]);$('batch-status').textContent='Complete: 3 distinct characters created in category “'+category+'”.';
 }catch(error){$('batch-status').textContent='Stopped after '+created.length+' successful character(s): '+error.message;await loadCharacters();}
 finally{$('build-category').disabled=false;}
};
$('scenario-form').onsubmit=async e=>{
 e.preventDefault();if(!selected)return;
 try{
  const d=formObject(e.target);
  await request('/'+encodeURIComponent(selected.id)+'/scenarios',jsonOptions(d));
  $('scenario-status').textContent='Scenario saved to '+selected.name;
  e.target.reset();await loadScenarios();
 }catch(error){$('scenario-status').textContent=error.message;}
};
$('upload-identity').onclick=async()=>{
 if(!selected)return;const file=$('identity-file').files[0];if(!file){$('identity-status').textContent='Choose an identity image first.';return;}
 const fd=new FormData();fd.append('file',file);
 try{const r=await request('/'+encodeURIComponent(selected.id)+'/identity',{method:'POST',body:fd});$('identity-status').textContent='Identity saved: '+r.bytes+' bytes';}
 catch(error){$('identity-status').textContent=error.message;}
};
$('upload-dataset').onclick=async()=>{
 if(!selected)return;const files=$('dataset-files').files;if(!files.length){$('identity-status').textContent='Choose dataset images first.';return;}
 const fd=new FormData();for(const file of files)fd.append('files',file);
 try{const r=await request('/'+encodeURIComponent(selected.id)+'/dataset',{method:'POST',body:fd});$('identity-status').textContent='Dataset images accepted: '+r.uploaded+'; rejected: '+r.rejected.length;}
 catch(error){$('identity-status').textContent=error.message;}
};
async function pollJob(jobId){
 const status=$('generation-status');let last='';
 for(;;){
  const r=await request('/'+encodeURIComponent(selected.id)+'/jobs/'+encodeURIComponent(jobId));
  const stages=(r.stages||[]).map(x=>x.stage).join(' → ');
  const message='Job '+jobId+' · '+r.state+(stages?'\n'+stages:'')+(r.error?'\n'+r.error:'');
  if(message!==last){status.textContent=message;last=message;}
  if(['done','failed','rejected'].includes(r.state)){
   $('artifacts').innerHTML='';
   for(let i=0;i<(r.artifacts||[]).length;i++){
    const url=API+'/'+encodeURIComponent(selected.id)+'/jobs/'+encodeURIComponent(jobId)+'/artifacts/'+i;
    const isVideo=/\.mp4$|\.webm$/i.test(r.artifacts[i]);
    const media=document.createElement(isVideo?'video':'img');media.src=url;
    if(isVideo){media.controls=true;media.playsInline=true;}
    $('artifacts').append(media);
   }
   if(r.state==='done'&&(r.artifacts||[]).length){
    lastCompletedJob=jobId;
    const save=document.createElement('button');save.type='button';save.className='btn secondary small';save.textContent='Save these results to an album';save.onclick=()=>saveCompletedJob(jobId);$('artifacts').append(save);
   }
   if(r.state==='done'&&!(r.artifacts||[]).length)status.textContent+='\nCompleted with no artifact paths returned.';
   return;
  }
  await new Promise(resolve=>setTimeout(resolve,2500));
 }
}
$('generate-form').onsubmit=async e=>{
 e.preventDefault();if(!selected)return;
 const d=formObject(e.target);d.beats=Number(d.beats);d.seed=Number(d.seed);
 if(!d.scenario_id)delete d.scenario_id;
 if(!d.face_filename)delete d.face_filename;
 $('generate-button').disabled=true;$('artifacts').innerHTML='';$('generation-status').textContent='Submitting to your Modal generation pipeline…';
 try{
  const r=await request('/'+encodeURIComponent(selected.id)+'/generate',jsonOptions(d));
  $('generation-status').textContent='Queued '+r.job+' · '+r.base+' · '+r.kind;
  await pollJob(r.job);
 }catch(error){$('generation-status').textContent='Generation failed: '+error.message;}
 finally{$('generate-button').disabled=false;}
};
loadCharacters().catch(showError);
loadAlbums().catch(e=>$('album-status').textContent='Library unavailable: '+e.message);
