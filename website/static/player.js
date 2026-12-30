/* Shows the example fighter in the browser. It reads the same files as a
   KivEnt game: her bones, her pictures and her moves. */
'use strict';

const RAD = Math.PI / 180;
const ORANGE = '#ff9929', BLUE = '#3994ff', WHITE = '#ffffff';
const SIDES = ['back', 'front'];

function shortest(angle) {
  // The same angle, between -180 and 180
  return ((angle + 180) % 360 + 360) % 360 - 180;
}

class Move {
  // The same calculation as in KivEnt
  constructor(data, bones) {
    this.loop = !!data.loop;
    const poses = data.poses.slice();
    this.times = poses.map(pose => pose.time);
    if (this.loop) {
      poses.push(poses[0]);
      this.times.push(data.length);
    }
    this.length = this.times[this.times.length - 1];
    this.shows = poses.map(pose => pose.show || {});
    this.rows = poses.map(pose => [
      pose.x || 0, pose.y || 0, pose.travel ?? data.travel ?? 0,
      ...bones.map(name => (pose.angles || {})[name] || 0)]);
    for (let i = 1; i < this.rows.length; i++)
      for (let c = 3; c < this.rows[i].length; c++)
        this.rows[i][c] = this.rows[i - 1][c]
          + shortest(this.rows[i][c] - this.rows[i - 1][c]);
    this.slopes = this.rows.map((row, i) => row.map((_, c) => this.slope(i, c)));
  }

  slope(i, c) {
    const t = this.times, last = t.length - 1;
    if (!last) return 0;
    let before, after;
    if (i > 0 && i < last) [before, after] = [i - 1, i];
    else if (this.loop) [before, after] = [last - 1, 0];
    else return 0;
    const speed = k => (this.rows[k + 1][c] - this.rows[k][c]) / (t[k + 1] - t[k]);
    const a = speed(before), b = speed(after);
    if (a * b <= 0) return 0;
    const m = t[before + 1] - t[before], n = t[after + 1] - t[after];
    return 3 * (m + n) / ((2 * n + m) / a + (n + 2 * m) / b);
  }

  showAt(time) {
    // The pictures it shows or hides, from a pose to the next one
    const last = this.times.length - 1;
    if (this.loop) time = ((time % this.length) + this.length) % this.length;
    let k = 0;
    while (k < last && this.times[k + 1] <= time) k++;
    return this.shows[k];
  }

  at(time) {
    const t = this.times, last = t.length - 1;
    if (this.loop) time = ((time % this.length) + this.length) % this.length;
    if (time <= 0 || !last) return this.rows[0].slice();
    if (time >= this.length) return this.rows[last].slice();
    let k = 0;
    while (t[k + 1] <= time) k++;
    const wide = t[k + 1] - t[k], s = (time - t[k]) / wide;
    const s2 = s * s, s3 = s2 * s;
    const h01 = 3 * s2 - 2 * s3, h00 = 1 - h01;
    const h10 = (s3 - 2 * s2 + s) * wide, h11 = (s3 - s2) * wide;
    return this.rows[k].map((a, c) => h00 * a + h01 * this.rows[k + 1][c]
      + h10 * this.slopes[k][c] + h11 * this.slopes[k + 1][c]);
  }
}

class Fighter {
  constructor(data, picture) {
    this.data = data;
    this.picture = picture;
    this.bones = data.skeleton.bones;
    this.names = this.bones.map(bone => bone.name);
    this.index = Object.fromEntries(this.names.map((name, i) => [name, i]));
    this.moves = Object.fromEntries(Object.entries(data.moves).map(
      ([name, move]) => [name, new Move(move, this.names)]));
    this.worn = new Set();
    this.loose = this.bones.map(() => null);
    this.play('stand');
    this.pose = this.move.at(0);
  }

  play(name, then) {
    // It goes over to the new move smoothly
    const old = this.pose;
    this.name = name;
    this.move = this.moves[name];
    this.then = then;
    this.time = 0;
    if (old) {
      const first = this.move.at(0);
      this.offset = old.map((value, c) => c === 2 ? 0 : c > 2
        ? shortest(value - first[c]) : value - first[c]);
      this.fade = 0;
    }
  }

  update(dt) {
    this.time += dt;
    if (!this.move.loop && this.time >= this.move.length && this.then)
      this.play(this.then);
    this.pose = this.move.at(this.time);
    if (this.offset) {
      this.fade += dt / .15;
      if (this.fade >= 1) this.offset = null;
      else {
        const s = this.fade, much = 1 - s * s * (3 - 2 * s);
        this.pose = this.pose.map((value, c) => value + this.offset[c] * much);
      }
    }
    // Small steps, or the loose bones swing too far
    const steps = Math.max(1, Math.round(dt * 120));
    for (let i = 0; i < steps; i++) this.place(this.pose, dt / steps);
  }

  place(pose, dt) {
    // Where every bone is: x, y and its angle, seen from the ground
    this.spots = [];
    this.bones.forEach((bone, i) => {
      let x = bone.x || 0, y = bone.y || 0;
      let angle = (bone.angle || 0) + pose[3 + i];
      if (bone.parent == null) {
        x += pose[0];
        y += pose[1];
      } else {
        const up = this.spots[this.index[bone.parent]];
        [x, y] = this.point(up, x, y);
        angle += up[2];
      }
      if (bone.follow && dt !== undefined) angle = this.swing(i, bone, angle, dt);
      this.spots.push([x, y, angle]);
    });
    return this.spots;
  }

  swing(i, bone, angle, dt) {
    const one = this.loose[i];
    if (!one || !dt) {
      this.loose[i] = {angle, speed: 0};
      return angle;
    }
    const pull = (2 * Math.PI * bone.follow) ** 2;
    const brake = 4 * Math.PI * bone.follow * (bone.calm ?? .6);
    const behind = shortest(angle - one.angle);
    one.speed += dt * (pull * behind - brake * one.speed);
    one.angle = angle - Math.min(Math.max(behind - dt * one.speed, -45), 45);
    return one.angle;
  }

  point([left, bottom, angle], x, y = 0) {
    const c = Math.cos(angle * RAD), s = Math.sin(angle * RAD);
    return [left + c * x - s * y, bottom + s * x + c * y];
  }

  spot(name) {
    return this.spots[this.index[name]];
  }

  // What the dots do, see Body in editing.py

  turn(pose, name, angle) {
    this.place(pose);
    const bone = this.bones[this.index[name]];
    const above = bone.parent ? this.spot(bone.parent)[2] : 0;
    pose[3 + this.index[name]] = shortest(angle - above - (bone.angle || 0));
    this.place(pose);
  }

  aim(pose, name, x, y) {
    const [a, b] = this.spot(name);
    this.turn(pose, name, Math.atan2(y - b, x - a) / RAD);
  }

  reach(pose, limb, side, x, y) {
    const [upper, lower, end] = (limb === 'arm'
      ? ['upper_arm', 'lower_arm', 'hand'] : ['thigh', 'shin', 'foot'])
      .map(name => `${name}_${side}`);
    this.place(pose);
    const kept = this.spot(end)[2], [left, bottom] = this.spot(upper);
    const a = this.bones[this.index[lower]].x, b = this.bones[this.index[end]].x;
    const far = Math.min(Math.max(Math.hypot(x - left, y - bottom),
      Math.abs(a - b) + 1), a + b - .5);
    let bend = shortest(pose[3 + this.index[lower]]);
    if (Math.abs(bend) < 3) bend = limb === 'arm' ? 1 : -1;
    bend = Math.sign(bend);
    const corner = Math.acos((a * a + far * far - b * b) / (2 * a * far)) / RAD;
    const knee = Math.acos((a * a + b * b - far * far) / (2 * a * b)) / RAD;
    const angle = Math.atan2(y - bottom, x - left) / RAD - bend * corner;
    this.turn(pose, upper, angle);
    this.turn(pose, lower, angle + bend * (180 - knee));
    this.turn(pose, end, kept);
  }

  // Drawing

  draw(pen) {
    const high = this.picture.height, show = this.move.showAt(this.time);
    for (const part of this.data.skeleton.parts) {
      const name = part.name || part.bone;
      if (!(show[name] ?? (!part.hidden || this.worn.has(name)))) continue;
      const [x, y, w, h] = this.data.atlas[part.image];
      const [a, b, angle] = this.spot(part.bone);
      pen.save();
      pen.translate(a, b);
      pen.rotate(angle * RAD);
      pen.translate(part.x, part.y);
      pen.scale(1, -1);
      pen.drawImage(this.picture, x, high - y - h, w, h,
        -part.width / 2, -part.height / 2, part.width, part.height);
      pen.restore();
    }
  }

  lines() {
    const arm = side => ['upper_arm', 'lower_arm', 'hand'].map(n => `${n}_${side}`);
    const leg = side => ['thigh', 'shin', 'foot'].map(n => `${n}_${side}`);
    return [[arm('back'), ORANGE, 18], [leg('back'), ORANGE, 28],
      [['hip', 'chest', 'head'], WHITE, 32], [leg('front'), BLUE, 28],
      [arm('front'), BLUE, 18]].map(([bones, color, end]) => [
      [...bones.map(name => this.spot(name).slice(0, 2)),
        this.point(this.spot(bones[2]), end)], color]);
  }

  drawBones(pen, dots = true) {
    pen.lineCap = pen.lineJoin = 'round';
    for (const [points, color] of this.lines()) {
      for (const [wide, paint] of [[5.4, '#141018'], [3, color]]) {
        pen.lineWidth = wide;
        pen.strokeStyle = paint;
        pen.beginPath();
        points.forEach(([x, y]) => pen.lineTo(x, y));
        pen.stroke();
      }
      if (!dots) continue;
      for (const [x, y] of points) {
        pen.beginPath();
        pen.arc(x, y, 4.2, 0, 7);
        pen.fillStyle = color;
        pen.fill();
        pen.lineWidth = 1.6;
        pen.strokeStyle = '#141018';
        pen.stroke();
      }
    }
  }

  drawAreas(pen, time) {
    const hit = this.data.moves[this.name].hit;
    const now = hit && time >= hit.from && time <= hit.to ? hit.with : '';
    for (const area of this.data.skeleton.areas) {
      if (area.bone === 'sword' && !this.worn.has('sword')) continue;
      const spot = this.spot(area.bone);
      pen.beginPath();
      pen.moveTo(...this.point(spot, area.start, area.y || 0));
      pen.lineTo(...this.point(spot, area.end, area.y || 0));
      pen.lineCap = 'round';
      pen.lineWidth = 2 * area.radius;
      pen.strokeStyle = area.name === now ? 'rgba(255,50,40,.8)'
        : 'rgba(60,190,235,.42)';
      pen.stroke();
    }
  }
}

let loading;
function loadFighter(root) {
  loading ||= Promise.all([
    fetch(`${root}static/fighter.json`).then(answer => answer.json()),
    new Promise((done, wrong) => {
      const picture = new Image();
      picture.onload = () => done(picture);
      picture.onerror = wrong;
      picture.src = `${root}static/fighter.png`;
    })]);
  return loading.then(([data, picture]) => new Fighter(data, picture));
}

class Stage {
  /* A canvas with her. high: so many of her pixels fit in the height */
  constructor(canvas, fighter, {high = 330, ground = .12, middle = .5} = {}) {
    Object.assign(this, {canvas, fighter, high, ground, middle});
    this.pen = canvas.getContext('2d');
    this.speed = 1;
    this.way = 0;
    this.show = {bones: false, areas: false};
    this.calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
    this.seen = true;
    new IntersectionObserver(([one]) => {
      this.seen = one.isIntersecting;
    }).observe(canvas);
    new ResizeObserver(() => this.fit()).observe(canvas);
    this.fit();
    let last = performance.now();
    const next = now => {
      const dt = Math.min((now - last) / 1000, .05) * this.speed;
      last = now;
      if (this.seen) this.tick(dt);
      requestAnimationFrame(next);
    };
    requestAnimationFrame(next);
  }

  fit() {
    const box = this.canvas.getBoundingClientRect();
    const sharp = Math.min(devicePixelRatio || 1, 2);
    this.canvas.width = box.width * sharp;
    this.canvas.height = box.height * sharp;
    this.sharp = sharp;
    this.zoom = box.height / this.high;
    this.wide = box.width;
    this.tall = box.height;
  }

  toBody(event) {
    const box = this.canvas.getBoundingClientRect();
    return [(event.clientX - box.left - this.wide * this.middle) / this.zoom - this.way,
      (this.tall * (1 - this.ground) - event.clientY + box.top) / this.zoom];
  }

  tick(dt) {
    if (this.posed) this.fighter.place(this.posed);
    else {
      this.fighter.update(this.calm && this.fighter.name === 'stand' ? 0 : dt);
      if (this.fighter.name === 'walk') {
        this.way += this.fighter.pose[2] * dt;
        const edge = this.wide / this.zoom * Math.max(this.middle, 1 - this.middle) + 80;
        if (this.way > edge) this.way = -edge;
      } else this.way *= Math.max(0, 1 - 6 * dt);
    }
    this.draw();
    this.after?.();
  }

  draw() {
    const pen = this.pen, k = this.sharp * this.zoom;
    pen.setTransform(1, 0, 0, 1, 0, 0);
    pen.clearRect(0, 0, this.canvas.width, this.canvas.height);
    pen.setTransform(k, 0, 0, -k, this.sharp * this.wide * this.middle + this.way * k,
      this.sharp * this.tall * (1 - this.ground));
    this.fighter.draw(pen);
    if (this.show.areas) this.fighter.drawAreas(pen, this.fighter.time);
    if (this.show.bones) this.fighter.drawBones(pen);
  }
}

function playMove(stage, name) {
  const fighter = stage.fighter;
  if (name === 'slash') fighter.worn.add('sword');
  else fighter.worn.delete('sword');
  fighter.play(name, fighter.moves[name].loop || name === 'fall' ? null : 'stand');
}

/* The first page: she shows her moves until somebody chooses one */
function startHero(root) {
  const canvas = document.querySelector('#hero-fighter');
  if (!canvas) return;
  loadFighter(root).then(fighter => {
    const stage = new Stage(canvas, fighter, {high: 356, ground: .07, middle: .47});
    stage.show.bones = true;
    const buttons = [...document.querySelectorAll('[data-move]')];
    const choose = name => {
      playMove(stage, name);
      buttons.forEach(one => one.setAttribute('aria-pressed', one.dataset.move === name));
    };
    const show = ['kick', 'stand', 'cross', 'stand', 'hammer', 'stand', 'slash', 'stand'];
    let turn = 0;
    let timer = stage.calm ? 0 : setInterval(() => {
      if (stage.seen && !document.hidden) choose(show[turn++ % show.length]);
    }, 1700);
    buttons.forEach(one => one.addEventListener('click', () => {
      clearInterval(timer);
      choose(one.dataset.move);
    }));
    document.querySelector('#hero-bones').addEventListener('click', event => {
      stage.show.bones = !stage.show.bones;
      event.currentTarget.setAttribute('aria-pressed', stage.show.bones);
    });
    document.querySelector('#hero-fighter-still')?.remove();
  }).catch(() => {});    // The picture stays there
}

/* The page with the demos */
function startDemos(root) {
  const canvas = document.querySelector('#demo-fighter');
  if (!canvas) return;
  loadFighter(root).then(fighter => {
    const stage = new Stage(canvas, fighter, {high: 340});
    const list = document.querySelector('#demo-moves');
    const time = document.querySelector('#demo-time');
    const says = document.querySelector('#demo-says');
    const TEXTS = {
      stand: 'She breathes, and waits. This move starts again at the end.',
      walk: 'Her feet stay on the ground while she goes forward.',
      jab: 'A quick punch with the front hand. It is light.',
      cross: 'A hard punch. Her shoulders and her hips turn with it.',
      kick: 'Her back foot goes higher than her head. It is very hard.',
      hammer: 'She winds up like on the icon, and her fist comes down.',
      block: 'Both hands open, in front of her face.',
      hit_head: 'What happens when somebody hits her head.',
      fall: 'She falls on her back, and stays there.',
      slash: 'The sword is a bone of its own, in her front hand.',
      bow: 'She says hello. Give her trousers and a hat for it.'};
    const order = Object.keys(TEXTS).filter(name => fighter.moves[name]);
    const choose = name => {
      playMove(stage, name);
      paused = false;
      stage.speed = speed;
      [...list.children].forEach(one => one.setAttribute(
        'aria-pressed', one.dataset.name === name));
      says.textContent = TEXTS[name];
    };
    let speed = 1, paused = false;
    for (const name of order) {
      const one = document.createElement('button');
      one.className = 'chip';
      one.dataset.name = name;
      one.textContent = name;
      one.addEventListener('click', () => choose(name));
      list.append(one);
    }
    document.querySelectorAll('[data-show]').forEach(one =>
      one.addEventListener('click', () => {
        const on = one.getAttribute('aria-pressed') !== 'true';
        one.setAttribute('aria-pressed', on);
        const what = one.dataset.show;
        if (what === 'bones' || what === 'areas') stage.show[what] = on;
        else if (on) fighter.worn.add(what);
        else fighter.worn.delete(what);
      }));
    document.querySelectorAll('[data-speed]').forEach(one =>
      one.addEventListener('click', () => {
        speed = stage.speed = +one.dataset.speed;
        document.querySelectorAll('[data-speed]').forEach(other =>
          other.setAttribute('aria-pressed', other === one));
      }));
    stage.after = () => {
      const move = fighter.move, now = move.loop ? fighter.time % move.length
        : Math.min(fighter.time, move.length);
      time.textContent = `${fighter.name}: ${now.toFixed(2)} of ${move.length.toFixed(2)} s`;
    };
    choose('kick');
  });
  startPlayground(root);
}

/* Drag her dots, like in Movent */
function startPlayground(root) {
  const canvas = document.querySelector('#playground');
  loadFighter(root).then(fighter => {
    const stage = new Stage(canvas, fighter, {high: 350});
    stage.show.bones = true;
    const first = () => fighter.moves.stand.at(0);
    let pose = stage.posed = first(), held = null;
    const saved = [];
    const handles = () => {
      const found = [['body', '', ...fighter.spot('hip')],
        ['chest', '', ...fighter.spot('head')],
        ['head', '', ...fighter.point(fighter.spot('head'), 32)]];
      for (const side of SIDES) {
        found.push(['arm', side, ...fighter.spot(`hand_${side}`)],
          ['leg', side, ...fighter.spot(`foot_${side}`)]);
      }
      return found;
    };
    const near = event => {
      const [x, y] = stage.toBody(event);
      const reach = (event.pointerType === 'touch' ? 34 : 20) / stage.zoom;
      return handles().map(one => [Math.hypot(one[2] - x, one[3] - y), one])
        .filter(([far]) => far < reach).sort((a, b) => a[0] - b[0])[0]?.[1];
    };
    canvas.addEventListener('pointerdown', event => {
      const found = near(event);
      if (!found) return;
      event.preventDefault();
      const [x, y] = stage.toBody(event);
      saved.push(pose.slice());
      held = {what: found[0], side: found[1], dx: found[2] - x, dy: found[3] - y};
      canvas.setPointerCapture(event.pointerId);
      canvas.classList.add('holding');
    });
    canvas.addEventListener('pointermove', event => {
      if (!held) {
        canvas.style.cursor = near(event) ? 'grab' : '';
        return;
      }
      let [x, y] = stage.toBody(event);
      x += held.dx;
      y += held.dy;
      fighter.place(pose);
      if (held.what === 'arm' || held.what === 'leg')
        fighter.reach(pose, held.what, held.side, x, y);
      else if (held.what === 'chest') fighter.aim(pose, 'chest', x, y);
      else if (held.what === 'head') fighter.aim(pose, 'head', x, y);
      else {
        // Her feet stay on their place
        const feet = SIDES.map(side => fighter.spot(`foot_${side}`).slice());
        pose[0] = x;
        pose[1] = Math.max(y, 20);
        SIDES.forEach((side, i) => {
          fighter.reach(pose, 'leg', side, feet[i][0], feet[i][1]);
          fighter.turn(pose, `foot_${side}`, feet[i][2]);
        });
      }
    });
    const drop = () => {
      held = null;
      canvas.classList.remove('holding');
    };
    canvas.addEventListener('pointerup', drop);
    canvas.addEventListener('pointercancel', drop);
    // On a phone, the page only stays still if you touch a dot
    canvas.addEventListener('touchstart', event => {
      if (held) event.preventDefault();
    }, {passive: false});
    canvas.addEventListener('touchmove', event => {
      if (held) event.preventDefault();
    }, {passive: false});
    document.querySelector('#play-undo').addEventListener('click', () => {
      if (saved.length) pose = stage.posed = saved.pop();
    });
    document.querySelector('#play-reset').addEventListener('click', () => {
      saved.push(pose.slice());
      pose = stage.posed = first();
    });
  });
}

window.Movent = {startHero, startDemos};
