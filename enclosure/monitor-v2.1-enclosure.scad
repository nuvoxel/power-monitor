// Dryer power monitor V2.1 enclosure: base + lid, 3D printed. From monitor-v1-enclosure.scad.
// Left:  mains bay. Cord in (top gland) -> 4x WAGO 221-613 (L1, L2, N, G: in / out / tap)
//        -> L1 through CT1, L2 through CT2 -> cord out (bottom gland).
//        L1/N/L2 taps -> board J1; CT leads -> J10 / J11. Relay wires (J3) leave through the
//        M16 knockout next to the bottom gland: closed as printed, cut it out only if used.
// Right: monitor-v2.1 PCB (162 x 118), mains edge toward the bay. Devkit USB through the top wall,
//        QWIIC1-3 through the right wall, air slots beside the ENV / MIC breakouts.
//
// Coordinates: X/Y = board seen from the component side, origin at its lower-left corner
// (Y = 118 - the board script's y); Z = up from the base's outside bottom.
// Render: openscad -D 'part="base"' -o monitor-v2.1-base.stl monitor-v2.1-enclosure.scad   (base | lid | assembly)
// Check:  part = check_base | check_lid | check_parts must all come out empty (parts cutting into each other).
//
// MEASURE AND CHECK BEFORE PRINTING: everything in the "measure" block.

part = "assembly";
$fn = 64;

// ---------------- measure ----------------
ct_od      = 33;    // PZEM-004T-100A CT ring OD: measured 32.15
ct_w       = 15.5;  // CT ring thickness along the wire: measured 15.25
ct_id      = 15;    // CT hole, measured ~15 (solid core: thread the conductor through first)
pzem_top   = 20;    // tallest part on the PZEM above its PCB
pzem_lift  = 11;    // our PCB top -> PZEM PCB bottom (11 mm M2.5 standoffs)
devkit_lift= 11;    // our PCB top -> devkit PCB bottom (socket + header plastic)
relay_h    = 16;    // K1
psu_h      = 17;    // HLK-5M05
usb_w = 26; usb_h = 10;  // both devkit USB-C ports
qwiic_z = [1, 10];  // plug opening above the PCB top: adapter soldered flat on its header (no socket)
gland_hole = 25.5;  // M25 cable gland (cord OD 13-18 mm)
relay_hole = 16.5;  // M16 cable gland
mount_screw = 4.5;
wago_w = 22.9; wago_d = 21.1; wago_h = 10.1;     // WAGO 221-613; wire entry on one 22.9 face

// ---------------- board (monitor-v2.1.kicad_pcb) ----------------
bw = 162; bh = 118; bt = 1.43;
function by(y) = bh - y;                          // board script y -> this file's Y
board_holes = [[4, by(113)], [106, by(4.5)], [157, by(113)], [4, by(4)], [158, by(4)], [100, by(95)]];  // H1-H6, M3 inserts (H1, H4 mains zone: nylon screws)
posts = [[11, by(52)], [34.5, by(23.5)], [11, by(98)], [51, by(90.5)], [75.5, by(58.5)], [81, by(34)],
         [128, by(65.5)], [96, by(114.5)], [158.5, by(70)], [155, by(97.5)]];   // plain supports, clear of every pad
// The PZEM standoffs have no boss: their M2.5 screw heads sit below the board.
pzem_y = [30.08, 62.08];                          // top hole row of each PZEM (script y)
usb_x = 129.2;
qwiic_y = [by(78.5), by(89.8), by(101.1)];
vent_y = [by(54), by(15)];                        // ENV / MIC breakouts
j1_y = [by(24.3), by(8)]; j3_y = [by(87.3), by(71)];

// ---------------- box ----------------
wall = 2.6; floor_t = 2.4; lid_t = 2.4;
boss_h = 5;
gap = 2;
mains_w = 78;                    // mains bay width (left of the board)

pcb_z   = floor_t + boss_h;
top_z   = pcb_z + bt;
pzem_z  = top_z + pzem_lift;
inner_h = ceil(max(pzem_z + 1.6 + pzem_top, top_z + relay_h, top_z + psu_h) + 3 - floor_t);
H       = floor_t + inner_h;

ix1 = bw + 1; iy0 = -gap; iy1 = bh + gap;
mx1 = -gap;                      // mains bay ends left of the board
mx0 = mx1 - mains_w;
L = ix1 - mx0 + 2*wall; Wd = iy1 - iy0 + 2*wall;
ox = mx0 - wall; oy = iy0 - wall;
r_corner = 6;
function u(d) = mx1 - d;         // distance into the bay from the board side

lug_r = 5.5;
lugs = [for (x = [ox, ox + L/2, ox + L]) for (y = [oy, oy + Wd]) [x, y]];
insert_d = 4.0; insert_depth = 6; m3_clear = 3.4;
ears = [for (x = [-12, 98]) for (s = [-1, 1]) [x, s]];

// mains bay layout
ct_z = floor_t + ct_od/2 + 1;
ct1 = [u(21), 19];               // L1, below the relay terminal
ct2 = [mx0 + 19, 44];            // L2
wagos = [[mx0 + 15, 70.25], [u(17), 70.25], [mx0 + 15, 96.25], [u(17), 96.25]];   // L2, L1, G, N
gz = floor_t + inner_h/2;
gland_top = u(39); gland_bot = u(22); relay_x = u(63);

module shell2d() { offset(r_corner) offset(-r_corner) translate([ox, oy]) square([L, Wd]); }
module outline2d() { union() { shell2d(); for (p = lugs) translate(p) circle(lug_r); } }

module boss(p, h, hole) {
    translate([p[0], p[1], 0]) difference() {
        cylinder(d = hole > 0 ? 8 : 7, h = h);
        if (hole > 0) translate([0, 0, h - insert_depth]) cylinder(d = hole, h = insert_depth + 0.1);
    }
}

module ct_cradle(c) {
    cw = ct_od + 8; cl = ct_w + 6;
    translate([c[0], c[1], 0]) difference() {
        translate([-cw/2, -cl/2, 0]) cube([cw, cl, ct_z]);
        translate([0, -ct_w/2 - 0.4, ct_z]) rotate([-90, 0, 0]) cylinder(d = ct_od + 0.8, h = ct_w + 0.8);
        translate([-cw/2 - 1, -2.5, floor_t + 1.5]) cube([cw + 2, 5, 2.2]);          // cable tie
        translate([0, -cl, ct_z]) rotate([-90, 0, 0]) cylinder(d = ct_id, h = 2*cl);
    }
}

function faces_left(c) = c[0] > (mx0 + mx1)/2;    // wire entries face the bay's centre line
module wago_holder(c) {
    t = 2; hw = 5;
    pw = wago_w + 0.6; pd = wago_d + 0.6;
    translate([c[0], c[1], floor_t]) rotate([0, 0, faces_left(c) ? 90 : -90]) difference() {
        translate([-pw/2 - t, -pd/2 - t, 0]) cube([pw + 2*t, pd + t, hw]);
        translate([-pw/2, -pd/2, -0.1]) cube([pw, pd + t + 1, hw + 1]);
    }
}

module ywall_hole(x, y, d, l) translate([x, y, gz]) rotate([-90, 0, 0]) cylinder(d = d, h = l);

module base() {
    difference() {
        union() {
            linear_extrude(H) difference() {
                outline2d();
                translate([mx0, iy0]) square([ix1 - mx0, iy1 - iy0]);
            }
            linear_extrude(floor_t) outline2d();
            for (e = ears) translate([e[0], e[1] < 0 ? oy : oy + Wd, 0]) linear_extrude(floor_t + 1) hull() {
                translate([-12, e[1] < 0 ? 0 : -1]) square([24, 1]);
                translate([0, e[1]*9]) circle(7);
            }
            // low barrier between the bay and the board, lowered where the terminals take their wires
            difference() {
                translate([mx1 - 2.4, iy0, 0]) cube([2.4, iy1 - iy0, top_z + 4]);
                for (r = [j1_y, j3_y]) translate([mx1 - 3, r[0], top_z + 0.5]) cube([4, r[1] - r[0], 5]);
            }
            for (p = board_holes) boss(p, pcb_z, insert_d);
            for (p = posts)       boss(p, pcb_z, 0);
            ct_cradle(ct1); ct_cradle(ct2);
            for (c = wagos) wago_holder(c);
        }
        for (p = lugs) translate([p[0], p[1], H - insert_depth]) cylinder(d = insert_d, h = insert_depth + 1);
        for (e = ears) translate([e[0], (e[1] < 0 ? oy : oy + Wd) + e[1]*9, -1]) cylinder(d = mount_screw, h = 10);
        ywall_hole(gland_top, iy1 - 1, gland_hole, wall + 2);
        ywall_hole(gland_bot, oy - 1, gland_hole, wall + 2);
        ywall_hole(relay_x, oy - 1, relay_hole, wall + 1 - 1.2);      // knockout: 1.2 mm left inside
        usb_z = top_z + devkit_lift + 1.6 + 1.6;
        translate([usb_x - usb_w/2, iy1 - 1, usb_z - usb_h/2]) cube([usb_w, wall + 2, usb_h]);
        for (y = qwiic_y) translate([ix1 - 1, y - 4.5, top_z + qwiic_z[0]]) cube([wall + 2, 9, qwiic_z[1] - qwiic_z[0]]);
        for (y = [vent_y[0]:4:vent_y[1]]) translate([ix1 - 1, y - 0.8, top_z + 2]) cube([wall + 2, 1.6, H - 8 - top_z - 2]);
        for (c = wagos) for (dy = [-(wago_w + 8)/2 + 1, (wago_w + 8)/2 - 4])      // cable-tie slots
            translate([c[0] - 1.5, c[1] + dy, -1]) cube([3, 3, floor_t + 2]);
    }
}

module lbl(t, x, y, s) translate([x, y, lid_t - 0.6]) linear_extrude(1)
    text(t, size = s, halign = "center", valign = "center", font = "Liberation Sans:style=Bold");

module lid() {
    mcx = (mx0 + mx1)/2; midy = (iy0 + iy1)/2;
    difference() {
        union() {
            linear_extrude(lid_t) outline2d();
            translate([0, 0, -3]) linear_extrude(3) difference() {
                translate([mx0 + 0.4, iy0 + 0.4]) square([ix1 - mx0 - 0.8, iy1 - iy0 - 0.8]);
                translate([mx0 + 1.6, iy0 + 1.6]) square([ix1 - mx0 - 3.2, iy1 - iy0 - 3.2]);
            }
        }
        for (p = lugs) translate([p[0], p[1], -4]) cylinder(d = m3_clear, h = lid_t + 5);
        for (p = lugs) translate([p[0], p[1], lid_t - 1.6]) cylinder(d = 6.2, h = 2);
        lbl("240V", mcx, midy + 12, 12);
        lbl("DISCONNECT", mcx, midy - 5, 6);
        lbl("BEFORE OPENING", mcx, midy - 15, 6);
        lbl("DRYER POWER", 80, midy + 4, 9);
        lbl("NuVoxel LLC  V2.1", 80, midy - 9, 5);
        lbl("USB", usb_x, iy1 - 7, 4);
        translate([ix1 - 7, by(89.8), 0]) rotate([0, 0, 90]) lbl("QWIIC", 0, 0, 4);
        lbl("RELAY", relay_x, iy0 + 7, 4);
    }
}

// ---------------- stand-ins for the assembly view and the checks ----------------
module blk(x0, y0, x1, y1, z, h) translate([x0, by(y1), z]) cube([x1 - x0, y1 - y0, h]);   // script coordinates
module board_ghost() color("darkgreen") difference() {
    translate([0, 0, pcb_z + 0.01]) cube([bw, bh, bt]);
    for (p = board_holes) translate([p[0], p[1], 0]) cylinder(d = 3.2, h = 20);
}
module parts_ghost() {
    z = top_z + 0.02;
    color("white") blk(34.1, 0.5, 75.6, 26.6, z, psu_h);
    color("khaki") blk(28.4, 103.2, 57.5, 116.5, z, relay_h);
    color("seagreen") { blk(0.4, 8, 11.3, 24.3, z, 11); blk(0.4, 71, 11.3, 87.3, z, 11);
                        blk(25.9, 31.9, 36.8, 43.1, z, 11); blk(25.9, 63.9, 36.8, 75.1, z, 11); }
    color("royalblue") blk(115.2, 0.5, 143.2, 63.5, top_z + devkit_lift, 1.6);
    color("silver") for (x = [121, 128.5]) blk(x, -0.5, x + 9, 7, top_z + devkit_lift + 1.6, 3.2);
    for (y = pzem_y) color("steelblue") { blk(38.1, y - 2.8, 112.9, y + 28, pzem_z, 1.6); blk(39, y - 1, 52, y + 25, pzem_z + 1.6, pzem_top); }
    for (y = [78.5, 89.8, 101.1]) color("crimson") blk(138.6, y - 4.1, 162, y + 4.1, top_z + 2.5, 4.6);
    color("crimson") { blk(144.3, 41.5, 159.5, 52.9, top_z + 2.5, 5); blk(144.3, 15.5, 159.5, 32.5, top_z + 2.5, 5);
                       blk(124.6, 92.6, 147.5, 115.3, top_z + 2.5, 5); }
}
module bay_ghost() {
    for (c = [ct1, ct2]) color("orange") translate([c[0], c[1] + ct_w/2, ct_z]) rotate([90, 0, 0])
        difference() { cylinder(d = ct_od, h = ct_w); translate([0, 0, -1]) cylinder(d = ct_id, h = ct_w + 2); }
    for (c = wagos) color("lightblue") translate([c[0], c[1], floor_t + 0.02])
        rotate([0, 0, faces_left(c) ? 90 : -90]) translate([-wago_w/2, -wago_d/2, 0]) cube([wago_w, wago_d, wago_h]);
    color("dimgray") {                                                // gland nuts and thread ends
        translate([gland_top, iy1 - 0.02, gz]) rotate([90, 0, 0]) cylinder(d = 36, h = 8);
        translate([gland_bot, iy0 + 0.02, gz]) rotate([-90, 0, 0]) cylinder(d = 36, h = 8);
        translate([relay_x, iy0 + 0.02, gz]) rotate([-90, 0, 0]) cylinder(d = 25, h = 8);
    }
}
module wires_ghost() {
    color("black") translate([ct1[0], iy0 + 1, ct_z]) rotate([-90, 0, 0]) cylinder(d = 5.3, h = 50);
    color("red")   translate([ct2[0], iy0 + 1, ct_z]) rotate([-90, 0, 0]) cylinder(d = 5.3, h = 60);
}

if (part == "base") base();
else if (part == "lid") translate([0, 0, lid_t]) rotate([180, 0, 0]) lid();
else if (part == "check_base") intersection() { base(); union() { board_ghost(); parts_ghost(); bay_ghost(); wires_ghost(); } }
else if (part == "check_lid")  intersection() { translate([0, 0, H + 0.01]) lid(); union() { base(); board_ghost(); parts_ghost(); bay_ghost(); } }
else if (part == "check_parts") intersection() { union() { board_ghost(); parts_ghost(); } bay_ghost(); }
else if (part == "open") { color("lightgray") base(); board_ghost(); parts_ghost(); bay_ghost(); wires_ghost(); }
else {
    color("lightgray") base();
    board_ghost(); parts_ghost(); bay_ghost(); wires_ghost();
    color("white", 0.3) translate([0, 0, H]) lid();
}

echo(str("OUTSIDE: ", L, " x ", Wd, " x ", H + lid_t, " mm; with lugs and ears ", L + 2*lug_r, " x ", Wd + 32, " mm; inner height ", inner_h));
