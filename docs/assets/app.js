/* Low-button builds: page behaviour. No dependencies.
   - stage switching on build pages
   - passive tree viewer (canvas, pan and zoom)
   - copy-to-clipboard buttons */
(function () {
	"use strict";
	document.documentElement.classList.add("js");

	// ---------- copy buttons ----------
	function copyText(text) {
		if (navigator.clipboard && window.isSecureContext) return navigator.clipboard.writeText(text);
		return new Promise(function (resolve, reject) {
			var area = document.createElement("textarea");
			area.value = text;
			area.style.position = "fixed";
			area.style.opacity = "0";
			document.body.appendChild(area);
			area.select();
			try { document.execCommand("copy") ? resolve() : reject(); } catch (e) { reject(e); }
			document.body.removeChild(area);
		});
	}
	document.addEventListener("click", function (event) {
		var button = event.target.closest("[data-copy]");
		if (!button) return;
		var source = document.getElementById(button.getAttribute("data-copy"));
		if (!source) return;
		copyText(source.textContent.trim()).then(function () {
			var label = button.textContent;
			button.setAttribute("data-copied", "");
			button.textContent = "";
			setTimeout(function () { button.removeAttribute("data-copied"); button.textContent = label; }, 1600);
		});
	});

	var build = window.BUILD;
	if (!build) return;

	// ---------- stages ----------
	var panels = Array.prototype.slice.call(document.querySelectorAll(".stage"));
	var links = Array.prototype.slice.call(document.querySelectorAll(".route a"));
	var viewer = null;
	var current = -1;

	function showStage(index, focus) {
		if (index < 0 || index >= panels.length) index = 0;
		current = index;
		panels.forEach(function (panel, i) { panel.hidden = i !== index; });
		links.forEach(function (link, i) {
			if (i === index) link.setAttribute("aria-current", "true"); else link.removeAttribute("aria-current");
		});
		var slot = panels[index].querySelector(".tree-slot");
		if (viewer && slot) {
			slot.appendChild(viewer.element);
			viewer.setStage(index);
		}
		if (focus) panels[index].querySelector("h3").focus({ preventScroll: false });
	}
	function stageFromHash() {
		var id = (location.hash || "").replace(/^#stage-/, "");
		for (var i = 0; i < panels.length; i++) if (panels[i].getAttribute("data-stage") === id) return i;
		return -1;
	}
	links.forEach(function (link, i) {
		link.addEventListener("click", function (event) {
			event.preventDefault();
			history.replaceState(null, "", "#stage-" + panels[i].getAttribute("data-stage"));
			showStage(i, false);
			var top = document.getElementById("stages");
			if (top && top.getBoundingClientRect().top < 0) top.scrollIntoView();
		});
	});
	window.addEventListener("hashchange", function () { var i = stageFromHash(); if (i >= 0) showStage(i, false); });

	// ---------- tree viewer ----------
	var COLOURS = { bg: "#151c25", edge: "#2c3a4b", node: "#40546b", have: "#5fb3a1", fresh: "#e0a84b", text: "#e6dfd0", muted: "#9aa7b4" };

	function TreeViewer(tree, data) {
		var self = this;
		this.element = document.createElement("div");
		this.element.className = "tree-block";
		this.element.innerHTML =
			'<div class="tree-frame"><canvas aria-label="Passive tree for this stage" role="img"></canvas>' +
			'<div class="tree-tools"><button type="button" data-z="in" aria-label="Zoom in">+</button>' +
			'<button type="button" data-z="out" aria-label="Zoom out">&minus;</button>' +
			'<button type="button" class="wide" data-z="fit">Fit</button></div>' +
			'<div class="tree-tip" hidden></div></div>' +
			'<div class="tree-key"><span><i style="background:' + COLOURS.fresh + '"></i>New at this stage</span>' +
			'<span><i style="background:' + COLOURS.have + '"></i>Taken earlier</span>' +
			'<span><i style="background:' + COLOURS.node + '"></i>Not taken</span><span>Drag to move, scroll or pinch to zoom, hover a passive for its text.</span></div>';
		this.canvas = this.element.querySelector("canvas");
		this.tip = this.element.querySelector(".tree-tip");
		this.ctx = this.canvas.getContext("2d");
		this.stage = 0;
		this.data = data;

		// index nodes: only the main tree and this build's ascendancy
		this.nodes = {};
		this.list = [];
		tree.nodes.forEach(function (n) {
			if (n[4] !== 0 && n[4] !== data.ascendancy) return;
			var node = { id: n[0], x: n[1], y: n[2], type: n[3], asc: n[4] !== 0, group: n[6], orbit: n[7] };
			var info = data.nodes[n[0]];
			if (info) { node.stage = info.st; node.name = info.n; node.stats = info.s; }
			self.nodes[node.id] = node;
			self.list.push(node);
		});
		this.edges = [];
		tree.edges.forEach(function (e) {
			var a = self.nodes[e[0]], b = self.nodes[e[1]];
			if (!a || !b) return;
			if (a.asc !== b.asc) return; // hide the link between the tree and the ascendancy cluster
			var edge = { a: a, b: b };
			if (a.group === b.group && a.orbit === b.orbit && a.orbit !== 0 && tree.groups[a.group]) {
				var c = tree.groups[a.group];
				edge.cx = c[0]; edge.cy = c[1];
				edge.r = Math.hypot(a.x - c[0], a.y - c[1]);
				edge.a0 = Math.atan2(a.y - c[1], a.x - c[0]);
				edge.a1 = Math.atan2(b.y - c[1], b.x - c[0]);
				var diff = edge.a1 - edge.a0;
				while (diff > Math.PI) diff -= 2 * Math.PI;
				while (diff < -Math.PI) diff += 2 * Math.PI;
				edge.ccw = diff < 0;
			}
			self.edges.push(edge);
		});

		this.view = { x: 0, y: 0, k: 1 };
		this.resize = this.resize.bind(this);
		window.addEventListener("resize", this.resize);
		this.bind();
	}

	TreeViewer.prototype.bounds = function (stage) {
		var minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity, any = false;
		this.list.forEach(function (n) {
			if (n.asc) return;
			if (n.stage === undefined || n.stage > stage) return;
			any = true;
			if (n.x < minX) minX = n.x; if (n.x > maxX) maxX = n.x;
			if (n.y < minY) minY = n.y; if (n.y > maxY) maxY = n.y;
		});
		if (!any) return { minX: -4000, minY: -4000, maxX: 4000, maxY: 4000 };
		return { minX: minX, minY: minY, maxX: maxX, maxY: maxY };
	};

	TreeViewer.prototype.fit = function () {
		// Frame the final tree so the view stays put while you step through stages.
		var b = this.bounds(this.data.stageCount - 1);
		var w = this.canvas.clientWidth, h = this.canvas.clientHeight;
		var pad = 700;
		var bw = b.maxX - b.minX + pad * 2, bh = b.maxY - b.minY + pad * 2;
		var k = Math.min(w / bw, h / bh);
		this.view.k = k;
		this.view.x = w / 2 - ((b.minX + b.maxX) / 2) * k;
		this.view.y = h / 2 - ((b.minY + b.maxY) / 2) * k;
		this.draw();
	};

	TreeViewer.prototype.resize = function () {
		var ratio = window.devicePixelRatio || 1;
		var w = this.canvas.clientWidth, h = this.canvas.clientHeight;
		if (!w || !h) return;
		var first = !this.sized;
		this.canvas.width = Math.round(w * ratio);
		this.canvas.height = Math.round(h * ratio);
		this.ratio = ratio;
		this.sized = true;
		if (first) this.fit(); else this.draw();
	};

	TreeViewer.prototype.setStage = function (stage) {
		this.stage = stage;
		if (!this.sized) this.resize(); else this.draw();
	};

	TreeViewer.prototype.state = function (node) {
		if (node.stage === undefined || node.stage > this.stage) return 0;
		return node.stage === this.stage ? 2 : 1;
	};

	TreeViewer.prototype.draw = function () {
		var ctx = this.ctx, v = this.view, self = this;
		if (!this.sized) return;
		ctx.setTransform(this.ratio, 0, 0, this.ratio, 0, 0);
		ctx.fillStyle = COLOURS.bg;
		ctx.fillRect(0, 0, this.canvas.clientWidth, this.canvas.clientHeight);
		ctx.translate(v.x, v.y);
		ctx.scale(v.k, v.k);
		var px = 1 / v.k;

		function strokeEdges(filter, colour, width) {
			ctx.beginPath();
			self.edges.forEach(function (e) {
				if (!filter(e)) return;
				if (e.r) {
					ctx.moveTo(e.a.x, e.a.y);
					ctx.arc(e.cx, e.cy, e.r, e.a0, e.a1, e.ccw);
				} else {
					ctx.moveTo(e.a.x, e.a.y);
					ctx.lineTo(e.b.x, e.b.y);
				}
			});
			ctx.strokeStyle = colour;
			ctx.lineWidth = width * px;
			ctx.stroke();
		}
		function edgeState(e) {
			var sa = self.state(e.a), sb = self.state(e.b);
			var startA = e.a.type === 4 || e.a.type === 5, startB = e.b.type === 4 || e.b.type === 5;
			if (startA && sb) return sb;
			if (startB && sa) return sa;
			if (!sa || !sb) return 0;
			return Math.max(sa, sb);
		}
		strokeEdges(function (e) { return edgeState(e) === 0; }, COLOURS.edge, 1);
		strokeEdges(function (e) { return edgeState(e) === 1; }, COLOURS.have, 2.5);
		strokeEdges(function (e) { return edgeState(e) === 2; }, COLOURS.fresh, 3);

		var sizes = [26, 46, 70, 46, 60, 60];
		function dots(wanted, colour, grow) {
			ctx.fillStyle = colour;
			ctx.beginPath();
			self.list.forEach(function (n) {
				if (self.state(n) !== wanted) return;
				var r = Math.max(sizes[n.type] * grow, 2.2 * px * (n.type === 0 ? 1 : 1.6));
				ctx.moveTo(n.x + r, n.y);
				if (n.type === 2 || n.type === 3) {
					ctx.rect(n.x - r, n.y - r, r * 2, r * 2);
				} else {
					ctx.arc(n.x, n.y, r, 0, Math.PI * 2);
				}
			});
			ctx.fill();
		}
		dots(0, COLOURS.node, 1);
		dots(1, COLOURS.have, 1.25);
		dots(2, COLOURS.fresh, 1.45);

		// labels for the notables and keystones taken at this stage
		var fontPx = 12;
		ctx.font = "600 " + fontPx * px + "px 'Public Sans', system-ui, sans-serif";
		ctx.textBaseline = "middle";
		var placed = [];
		this.list.forEach(function (n) {
			var st = self.state(n);
			if (!st || n.type === 0 || n.type >= 4 || !n.name) return;
			if (st === 1 && v.k < 0.09) return;
			var x = n.x + (sizes[n.type] * 1.5 + 6 * px), y = n.y;
			var w = ctx.measureText(n.name).width, h = fontPx * px * 1.2;
			for (var i = 0; i < placed.length; i++) {
				var p = placed[i];
				if (x < p.x + p.w && x + w > p.x && y - h / 2 < p.y + p.h / 2 && y + h / 2 > p.y - p.h / 2) return;
			}
			placed.push({ x: x, y: y, w: w, h: h });
			ctx.lineJoin = "round";
			ctx.lineWidth = 4 * px;
			ctx.strokeStyle = COLOURS.bg;
			ctx.strokeText(n.name, x, y);
			ctx.fillStyle = st === 2 ? COLOURS.fresh : COLOURS.text;
			ctx.fillText(n.name, x, y);
		});
	};

	TreeViewer.prototype.zoomAt = function (cx, cy, factor) {
		var v = this.view;
		var k = Math.min(Math.max(v.k * factor, 0.012), 0.9);
		factor = k / v.k;
		v.x = cx - (cx - v.x) * factor;
		v.y = cy - (cy - v.y) * factor;
		v.k = k;
		this.draw();
	};

	TreeViewer.prototype.bind = function () {
		var self = this, canvas = this.canvas, pointers = {}, lastDist = 0;
		function local(event) { var r = canvas.getBoundingClientRect(); return { x: event.clientX - r.left, y: event.clientY - r.top }; }
		canvas.addEventListener("wheel", function (event) {
			event.preventDefault();
			var p = local(event);
			self.zoomAt(p.x, p.y, event.deltaY < 0 ? 1.18 : 1 / 1.18);
		}, { passive: false });
		canvas.addEventListener("pointerdown", function (event) {
			canvas.setPointerCapture(event.pointerId);
			pointers[event.pointerId] = local(event);
			lastDist = 0;
			self.tip.hidden = true;
		});
		canvas.addEventListener("pointermove", function (event) {
			var p = local(event), ids = Object.keys(pointers);
			if (pointers[event.pointerId]) {
				if (ids.length === 1) {
					self.view.x += p.x - pointers[event.pointerId].x;
					self.view.y += p.y - pointers[event.pointerId].y;
					pointers[event.pointerId] = p;
					self.draw();
				} else if (ids.length === 2) {
					pointers[event.pointerId] = p;
					var a = pointers[ids[0]], b = pointers[ids[1]];
					var dist = Math.hypot(a.x - b.x, a.y - b.y);
					if (lastDist) self.zoomAt((a.x + b.x) / 2, (a.y + b.y) / 2, dist / lastDist);
					lastDist = dist;
				}
				return;
			}
			self.hover(p);
		});
		function release(event) { delete pointers[event.pointerId]; lastDist = 0; }
		canvas.addEventListener("pointerup", release);
		canvas.addEventListener("pointercancel", release);
		canvas.addEventListener("pointerleave", function () { self.tip.hidden = true; });
		this.element.querySelector(".tree-tools").addEventListener("click", function (event) {
			var z = event.target.getAttribute("data-z");
			if (!z) return;
			if (z === "fit") return self.fit();
			self.zoomAt(canvas.clientWidth / 2, canvas.clientHeight / 2, z === "in" ? 1.4 : 1 / 1.4);
		});
	};

	TreeViewer.prototype.hover = function (p) {
		var v = this.view, wx = (p.x - v.x) / v.k, wy = (p.y - v.y) / v.k;
		var best = null, bestD = Math.pow(Math.max(90, 14 / v.k), 2);
		this.list.forEach(function (n) {
			if (!n.name) return;
			var d = (n.x - wx) * (n.x - wx) + (n.y - wy) * (n.y - wy);
			if (d < bestD) { bestD = d; best = n; }
		});
		if (!best) { this.tip.hidden = true; return; }
		var when = best.stage > this.stage ? "Taken later, at " + this.data.stageLabels[best.stage]
			: best.stage === this.stage ? "New at this stage" : "Taken at " + this.data.stageLabels[best.stage];
		this.tip.innerHTML = "";
		var title = document.createElement("b");
		title.textContent = best.name;
		this.tip.appendChild(title);
		(best.stats || []).forEach(function (line) {
			var row = document.createElement("div");
			row.textContent = line;
			this.tip.appendChild(row);
		}, this);
		var note = document.createElement("span");
		note.textContent = when;
		this.tip.appendChild(note);
		this.tip.hidden = false;
		var frame = this.canvas.getBoundingClientRect();
		var left = Math.min(p.x + 14, frame.width - this.tip.offsetWidth - 8);
		var top = Math.min(p.y + 14, frame.height - this.tip.offsetHeight - 8);
		this.tip.style.left = Math.max(8, left) + "px";
		this.tip.style.top = Math.max(8, top) + "px";
	};

	if (window.TREE && panels.length) viewer = new TreeViewer(window.TREE, build);
	if (panels.length) {
		var start = stageFromHash();
		showStage(start >= 0 ? start : 0, false);
	}
})();
