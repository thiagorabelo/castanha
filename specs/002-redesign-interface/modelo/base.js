// Shared sample data and behaviour of the mock-ups. Each model defines window.M (its templates).
const IDEAS = [
  ['Agendamento de atendimento por WhatsApp','Em avaliação','18/12/2026',4.7,132],
  ['Painel de filas em tempo real nas zonas eleitorais','Priorizada','02/12/2026',4.6,208],
  ['Banco de talentos interno para projetos entre setores','Em avaliação','15/12/2026',4.3,87],
  ['Modelos prontos de documentos no processo eletrônico','Em execução','20/11/2026',4.8,241],
  ['Carona solidária entre servidores da capital','Avaliação encerrada','11/11/2026',3.6,54],
  ['Treinamento de mesários com simulador de urna','Levada à gestão','28/11/2026',4.5,176],
  ['Reaproveitamento de computadores em escolas públicas','Implantada','03/10/2026',4.9,263],
  ['Mapa de acessibilidade dos locais de votação','Em avaliação','21/12/2026',null,0],
  ['Boletim semanal em áudio para os cartórios do interior','Em avaliação','09/12/2026',3.9,41],
].map(([title,status,date,avg,votes],id)=>({id,title,status,date,avg,votes}));
const STEPS=['Em avaliação','Avaliação encerrada','Levada à gestão','Priorizada','Em execução','Implantada'];
const DESC=['Hoje o eleitor precisa ligar ou ir ao cartório para marcar um horário. Muita gente desiste ou aparece sem os documentos certos.','A proposta é usar o WhatsApp para agendar, confirmar e lembrar o atendimento, com a lista de documentos de cada serviço.','O piloto pode começar em uma zona da capital e uma do interior.'];
const COMMENTS=[['Servidora Exemplo A','19/12/2026','Aqui no cartório isso reduziria bastante a fila da manhã.'],['Servidor Exemplo B','20/12/2026','Dá para avisar também quando o título estiver pronto?']];
const num=v=>v.toFixed(1).replace('.',',');
const stars=v=>`<span class="stars" aria-hidden="true"><i style="width:${(v||0)*20}%">★★★★★</i>★★★★★</span>`;
const slug=s=>s.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().replace(/ /g,'-');
const badge=s=>`<span class="badge ${slug(s)}">${s}</span>`;
const score=i=>i.avg===null?'<span class="none">Sem avaliações</span>':`<b>${num(i.avg)}</b> ${stars(i.avg)} <span>${i.votes} votos</span>`;
const track=s=>`<ol class="track" aria-label="Etapa: ${s}">${STEPS.map((x,n)=>`<li class="${n<=STEPS.indexOf(s)?'on':''}"${x===s?' aria-current="step"':''}><span>${x}</span></li>`).join('')}</ol>`;
const filters=()=>`<form class="filters" role="search" onsubmit="return false">
 <label class="q">Buscar<input id="q" type="search" placeholder="Palavra do título"></label>
 <label>Status<select id="st"><option value="">Todos</option>${STEPS.map(s=>`<option>${s}</option>`).join('')}</select></label>
 <label>Ordenar por<select id="so"><option value="">Mais recentes</option><option value="r">Melhor avaliadas</option></select></label></form>
 <p class="count" id="count" role="status"></p>`;
const vote=()=>`<fieldset class="vote"><legend>Sua nota</legend>${[1,2,3,4,5].map(n=>`<label><input type="radio" name="nota" value="${n}"><span class="sr">${n} de 5</span><i aria-hidden="true">★</i></label>`).join('')}</fieldset>`;
const comments=()=>`<h2>Discussão</h2><ul class="comments">${COMMENTS.map(c=>`<li><b>${c[0]}</b> <small>${c[1]}</small><p>${c[2]}</p><button class="link">Responder</button></li>`).join('')}</ul>
 <label class="new">Seu comentário<textarea rows="3"></textarea></label><button class="btn">Comentar</button>`;
const desc=()=>DESC.map(p=>`<p>${p}</p>`).join('');
const secret='<p class="secret">O nome do autor fica em sigilo durante a avaliação.</p>';
const INTRO='O sistema de ideias de inovação do Cajuína LAB, o Laboratório de Inovação do TRE-PI.';
const DO=[['Cadastre','Registre a sua ideia. Se quiser, a IA dá uma orientação.'],['Avalie','Dê de 1 a 5 estrelas às ideias dos colegas.'],['Comente','Ajude a melhorar as propostas.']];
// The dashboard and "Minhas ideias" exist only in models that define M.panel and M.mine.
const EXTRA=()=>({painel:M.panel,minhas:M.mine,nova:M.form,perfis:M.roles,privacidade:M.privacy,sair:M.leave,recusado:M.refused,rascunho:M.draft,restrita:M.forbidden,perdida:M.lost});
const screen=()=>{const h=location.hash.slice(1)||'inicio';return h.startsWith('ideia')?'ideia':h.startsWith('nova')&&M.form?'nova':h.startsWith('rascunho')&&M.draft?'rascunho':h.startsWith('recusado')&&M.refused?'recusado':h==='inicio'||EXTRA()[h]?h:'catalogo'};
const nav=()=>[['catalogo','Catálogo'],['minhas','Minhas ideias'],['painel','Painel da Gestão'],...(M.roles?[['perfis','Perfis']]:[])].map(([h,t])=>`<a href="#${EXTRA()[h]?h:'catalogo'}"${h===(['nova','rascunho'].includes(screen())?'minhas':EXTRA()[screen()]?screen():'catalogo')?' aria-current="page"':''}>${t}</a>`).join('');

function list(){
  const v=id=>document.getElementById(id).value, q=v('q').toLowerCase();
  const key=i=>i.date.split('/').reverse().join('');
  const hid=M.hiddenIdeas&&showHidden;
  const r=[...IDEAS,...(hid?M.hiddenIdeas():[])].filter(i=>(hid||!i.hidden)&&i.title.toLowerCase().includes(q)&&(!v('st')||i.status===v('st')))
    .sort((a,b)=>v('so')?(b.avg||0)-(a.avg||0):key(b).localeCompare(key(a)));
  document.getElementById('count').textContent=r.length===1?'1 ideia encontrada':r.length?`${r.length} ideias encontradas`:'Nenhuma ideia encontrada. Mude a busca ou o status.';
  document.getElementById('list').innerHTML=r.map(M.item).join('');
}
function route(){
  const h=location.hash.slice(1)||'inicio', view=screen();
  const idea=IDEAS[+h.split('-')[1]||0];
  document.body.className=view;
  document.getElementById('app').innerHTML=M.shell(view==='inicio'?M.home():view==='ideia'?M.idea(idea):EXTRA()[view]?EXTRA()[view]():M.catalog(),view);
  if(view==='catalogo'){list();['q','st','so'].forEach(id=>document.getElementById(id).oninput=list)}
  document.querySelectorAll('.vote input').forEach(e=>e.onchange=()=>document.querySelectorAll('.vote label').forEach((l,n)=>l.classList.toggle('on',n<e.value)));
  document.querySelectorAll('.models [data-v]').forEach(a=>a.toggleAttribute('data-on',a.dataset.v===view));
  scrollTo(0,0);
}
const file=location.pathname.split('/').pop();
document.body.innerHTML=`<div class="models"><a href="index.html">← Todos os modelos</a><b>${document.title}</b><span>Telas: <a data-v="inicio" href="#inicio">Início</a> <a data-v="catalogo" href="#catalogo">Catálogo</a> <a data-v="ideia" href="#ideia-0">Ideia</a>${M.form?' <a data-v="nova" href="#nova">Cadastrar</a>':''}${M.draft?' <a data-v="rascunho" href="#rascunho-0">Rascunho</a>':''}${M.mine?' <a data-v="minhas" href="#minhas">Minhas ideias</a>':''}${M.panel?' <a data-v="painel" href="#painel">Painel</a>':''}${M.roles?' <a data-v="perfis" href="#perfis">Perfis</a> <a data-v="privacidade" href="#privacidade">Privacidade</a> <a data-v="sair" href="#sair">Sair</a> <a data-v="recusado" href="#recusado">Recusado</a> <a data-v="restrita" href="#restrita">Restrita</a> <a data-v="perdida" href="#perdida">Não encontrada</a>':''}</span></div><div id="app"></div>`;
addEventListener('hashchange',route); route();
