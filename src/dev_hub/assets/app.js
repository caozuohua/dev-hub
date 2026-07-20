const $ = (id) => document.getElementById(id);
let projects = [];
let selectedCategory = 'all';

async function getJson(path) {
  const response = await fetch(path, {headers: {'Accept': 'application/json'}});
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || `HTTP ${response.status}`);
  return data;
}

function safeHttpLink(value) {
  try {
    const url = new URL(value);
    return ['http:', 'https:'].includes(url.protocol) ? url.href : null;
  } catch { return null; }
}

function node(tag, className, content) {
  const element = document.createElement(tag);
  if (className) element.className = className;
  if (content != null) element.textContent = content;
  return element;
}

function statusLabel(project) {
  const state = project.health_status.state;
  if (state === 'online') return ['online', `在线 · ${project.health_status.latency_ms} 毫秒`];
  if (state === 'offline') return ['offline', '离线'];
  if (state === 'blocked') return ['blocked', '已阻止远程检查'];
  if (state === 'invalid') return ['blocked', '健康配置无效'];
  return ['', '未监控'];
}

function projectCard(project) {
  const card = node('article', 'project');
  const top = node('div', 'project-top');
  const titleBox = node('div');
  titleBox.append(node('h3', '', project.display_name));
  const [tone, label] = statusLabel(project);
  const status = node('span', `status ${tone}`);
  status.append(node('i'), document.createTextNode(label));
  top.append(titleBox, status);
  card.append(top);
  if (project.description) card.append(node('p', 'project-description', project.description));

  const meta = node('div', 'project-meta');
  const branch = node('span', '', '当前分支'); branch.append(node('b', '', project.git.branch || '—'));
  const dirty = node('span', '', '未提交改动'); dirty.append(node('b', '', project.git.dirty == null ? '—' : String(project.git.dirty)));
  meta.append(branch, dirty);
  card.append(meta);

  const links = node('div', 'project-links');
  [['控制台', project.links.dashboard], ['主页', project.links.homepage], ['仓库', project.links.repository]].forEach(([labelText, value]) => {
    const href = value && safeHttpLink(value);
    if (!href) return;
    const link = node('a', '', labelText); link.href = href; link.target = '_blank'; link.rel = 'noopener noreferrer'; links.append(link);
  });
  if (links.children.length) card.append(links);
  return card;
}

function renderProjects() {
  const query = $('search').value.trim().toLowerCase();
  const visible = projects.filter((project) => {
    const matchesCategory = selectedCategory === 'all' || project.category === selectedCategory;
    const haystack = `${project.display_name} ${project.id} ${project.category} ${project.path}`.toLowerCase();
    return matchesCategory && haystack.includes(query);
  });
  $('projects').replaceChildren(...(visible.length ? visible.map(projectCard) : [node('div', 'empty', '没有匹配的项目') ]));
}

function renderFilters() {
  const categoryNames = {agent: '智能体', knowledge: '知识工具', platform: '平台', portfolio: '作品', tool: '工具', data: '数据', web: '网页', other: '其他'};
  const categories = [...new Set(projects.map((project) => project.category))].sort();
  const buttons = [['all', '全部'], ...categories.map((value) => [value, categoryNames[value] || '其他'])].map(([value, label]) => {
    const button = node('button', value === selectedCategory ? 'active' : '', label);
    button.dataset.category = value;
    button.addEventListener('click', () => { selectedCategory = value; renderFilters(); renderProjects(); });
    return button;
  });
  $('filters').replaceChildren(...buttons);
}

function renderCandidates(candidates) {
  const stackNames = {python: 'Python', node: 'Node.js', go: 'Go', rust: 'Rust', docker: 'Docker', 'static-web': '静态网页'};
  $('candidates').textContent = String(candidates.length);
  const values = candidates.slice(0, 12).map((candidate) => {
    const item = node('div', 'candidate');
    const stack = candidate.detected_stack.map((value) => stackNames[value] || value).join(' · ');
    item.append(node('b', '', candidate.name), node('span', '', stack || '技术栈未识别'));
    return item;
  });
  $('candidate-list').replaceChildren(...(values.length ? values : [node('p', 'empty', '没有待纳入项目') ]));
}

async function refresh() {
  $('refresh').disabled = true;
  try {
    const [projectData, discoveryData] = await Promise.all([getJson('/api/projects'), getJson('/api/discovery')]);
    projects = projectData.projects;
    $('registered').textContent = String(projects.length);
    $('online').textContent = String(projects.filter((project) => project.health_status.state === 'online').length);
    $('dirty').textContent = String(projects.filter((project) => (project.git.dirty || 0) > 0).length);
    renderFilters(); renderProjects(); renderCandidates(discoveryData.candidates);
    $('updated').textContent = `更新于 ${new Date().toLocaleTimeString('zh-CN')}`;
  } catch (error) {
    $('projects').replaceChildren(node('div', 'empty', `状态读取失败：${error.message}`));
  } finally { $('refresh').disabled = false; }
}

$('search').addEventListener('input', renderProjects);
$('refresh').addEventListener('click', refresh);
refresh();
setInterval(refresh, 15000);
