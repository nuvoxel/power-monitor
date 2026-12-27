// Dryer power monitor V2.1: holder for the board, 4 WAGO 221-613 and both CTs, to go inside a bought
// plastic junction box (the one-piece printed box in monitor-v2.1-enclosure.scad warps).
// Two open pieces that key together, so there is no large flat area to shrink:
//   frame = board (162 x 118) on M3 inserts and plain posts;  tray = mains side (CTs, WAGOs).
// Coordinates as monitor-v2.1-enclosure.scad: X/Y from the board's lower-left corner, component side up.
// Render: openscad --backend=manifold -D 'part="frame"' -o monitor-v2.1-holder-frame.stl monitor-v2.1-holder.scad   (frame | tray | assembly)
// Check:  part = check_frame | check_tray | check_joint must come out empty.
// PLASTIC BOX ONLY: the board's live copper faces down, 9 mm above the box floor.
use <monitor-v2.1-enclosure.scad>

part = "assembly";
$fn = 64;

// measure
ct_od = 33; ct_w = 15.5; ct_id = 15;          // PZEM-004T-100A CT ring
wago_w = 22.9; wago_d = 21.1;                 // WAGO 221-613
mount_d = 4.5;                                // M4 to the box floor

bh = 118;
function by(y) = bh - y;
frame_t = 4; boss_h = 5; pcb_z = frame_t + boss_h;      // 5 mm under the board for solder joints and M2.5 heads
rail = 9;
insert_d = 4.0; insert_depth = 6;
H1 = [4, by(113)]; H2 = [106, by(4.5)]; H3 = [157, by(113)]; H4 = [4, by(4)]; H5 = [158, by(4)]; H6 = [100, by(95)];
P1 = [11, by(52)]; P2 = [34.5, by(23.5)]; P3 = [11, by(98)]; P4 = [51, by(90.5)]; P5 = [75.5, by(58.5)]; P6 = [81, by(34)];
P7 = [128, by(65.5)]; P8 = [96, by(114.5)]; P9 = [158.5, by(70)]; P10 = [155, by(97.5)];
holes = [H1, H2, H3, H4, H5, H6];
posts = [P1, P2, P3, P4, P5, P6, P7, P8, P9, P10];
rails = [[H4, P1], [P1, P3], [P3, H1], [H4, H2], [H2, H5], [H1, P8], [P8, H3], [H3, P10], [P10, P9], [P9, H5],
         [P1, P5], [P5, P7], [P7, P9], [P5, P6], [P6, H2], [P3, P4], [P4, H6], [H6, P8], [P2, [34.5, by(4.2)]]];
frame_mounts = [[20, -6], [138, -6], [20, bh + 6], [138, bh + 6]];

// mains tray
tx0 = -83; tx1 = -4; ty0 = 3; ty1 = 117; tray_t = 3;
ct_z = tray_t + ct_od/2 + 1;
ct1 = [-25.5, 14.5]; ct2 = [-61.5, 36.5];                                        // L1, L2
wagos = [[-65, 66], [-19, 66], [-65, 97], [-19, 97]];       // L2, L1, G, N
tray_mounts = [[-72, 14], [-14, 43], [-42, 83]];
keys = [31, 83];                                                         // y of the two joints

module bar(a, b, w = rail) hull() { translate(a) circle(d = w); translate(b) circle(d = w); }
module key2d(y, c = 0) offset(delta = c) { translate([-5, y - 4]) square([8, 8]); translate([5.5, y]) circle(d = 13); }

module frame() {
    difference() {
        union() {
            linear_extrude(frame_t) {
                for (r = rails) bar(r[0], r[1]);
                for (m = frame_mounts) bar(m, [m[0], m[1] < 0 ? 4 : bh - 4], 12);
                for (y = keys) translate([-2.5, y - 12]) square([18, 24]);                // joint pads
            }
            for (p = holes) translate(p) cylinder(d = 8, h = pcb_z);
            for (p = posts) translate(p) cylinder(d = 7, h = pcb_z);
        }
        for (p = holes) translate([p[0], p[1], pcb_z - insert_depth]) cylinder(d = insert_d, h = insert_depth + 1);
        for (m = frame_mounts) translate([m[0], m[1], -1]) cylinder(d = mount_d, h = 10);
        for (y = keys) translate([0, 0, -1]) linear_extrude(frame_t + 2) key2d(y, 0.25);
    }
}

module ct_cradle(c) {
    cw = ct_od + 8; cl = ct_w + 6; top = tray_t + 14;            // holds the lower part of the ring; a cable tie does the rest
    translate([c[0], c[1], 0]) difference() {
        translate([-cw/2, -cl/2, 0]) cube([cw, cl, top]);
        translate([0, -ct_w/2 - 0.4, ct_z]) rotate([-90, 0, 0]) cylinder(d = ct_od + 0.8, h = ct_w + 0.8);
        translate([-cw/2 - 1, -2.5, -0.1]) cube([cw + 2, 5, 2]);             // cable tie, under the ring
    }
}
function faces_left(c) = c[0] > -42;                          // wire entries face the tray's centre line
module wago_holder(c) {
    t = 2; hw = 6; pw = wago_w + 0.6; pd = wago_d + 0.6;
    translate([c[0], c[1], 0]) rotate([0, 0, faces_left(c) ? 90 : -90]) difference() {
        translate([-pw/2 - t, -pd/2 - t, 0]) cube([pw + 2*t, pd + t, tray_t + hw]);
        translate([-pw/2, -pd/2, tray_t]) cube([pw, pd + t + 1, hw + 1]);
    }
}
module tray(joined = true) {
    difference() {
        union() {
            linear_extrude(tray_t) difference() {
                offset(4) offset(-4) translate([tx0, ty0]) square([tx1 - tx0, ty1 - ty0]);
                for (w = [[-50, 91, 16, 18], [-50, 58, 16, 16], [-37, 34, 16, 12], [-63, 8, 14, 13]])   // [x, y, w, h]
                    translate([w[0], w[1]]) offset(3) offset(-3) square([w[2], w[3]]);
            }
            if (joined) linear_extrude(tray_t) for (y = keys) key2d(y);
            ct_cradle(ct1); ct_cradle(ct2);
            for (c = wagos) wago_holder(c);
        }
        for (m = tray_mounts) translate([m[0], m[1], -1]) cylinder(d = mount_d, h = 10);
        for (c = wagos) for (s = [-1, 1]) translate([c[0] - 2, c[1] + s*15.5 - 1.1, -1]) cube([4, 2.2, 20]);   // cable-tie slots
    }
}

module on_board() translate([0, 0, pcb_z - 7.4]) children();     // the enclosure file's board sits at z 7.4
module board_all() on_board() { board_ghost(); parts_ghost(); }
module mains_all() {
    for (c = [ct1, ct2]) {
        color("orange") translate([c[0], c[1] + ct_w/2, ct_z]) rotate([90, 0, 0]) difference() { cylinder(d = ct_od, h = ct_w); translate([0, 0, -1]) cylinder(d = ct_id, h = ct_w + 2); }
        color(c == ct1 ? "black" : "red") translate([c[0], -10, ct_z]) rotate([-90, 0, 0]) cylinder(d = 5.3, h = c[1] + 30);   // the dryer conductor
    }
    for (c = wagos) color("lightblue") translate([c[0], c[1], tray_t + 0.02]) rotate([0, 0, faces_left(c) ? 90 : -90]) translate([-wago_w/2, -wago_d/2, 0]) cube([wago_w, wago_d, 10.1]);
}

if (part == "frame") frame();
else if (part == "tray") tray();
else if (part == "tray_only") tray(false);      // without the keys: for monitor-v2.1-flat-box.scad, where the board sits on standoffs
else if (part == "check_frame") intersection() { frame(); union() { board_all(); mains_all(); } }
else if (part == "check_tray")  intersection() { tray();  union() { board_all(); mains_all(); } }
else if (part == "check_joint") intersection() { frame(); tray(); }
else { color("gainsboro") frame(); color("lightsteelblue") tray(); if (part == "assembly") { board_all(); mains_all(); } }
