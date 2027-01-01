from sound import Track
s = Track(bpm=150, beats=52)
for b in (0, 2, 4, 6, 8, 9, 10, 10.6, 11): s.heartbeat(b)
for i in range(9): s.tick(i * .24)
for i in range(16): s.tick(4 + i * .13)
s.drone(0, 11.4); s.riser(8, 11.4); s.silence(11.5, 11.98); s.boom(12, 1.1)
A = [77, None, 77, 80, None, 77, 76, None, 77, None, 84, 82, None, 80, 77, 76]; C = [77, 77, None, 84, None, 82, 80, None]
s.groove(12, 12); s.riff(A, 12); s.riff(C, 20)
for b in (16, 20, 21.33, 22.67, 26): s.whoosh(b)
s.boom(24, .7); s.kick(24); s.kick(25.5); s.boom(26, .6); s.groove(26, 6, hats=2); s.riff(C, 28)
s.boom(32, .5); s.heartbeat(33.5); s.heartbeat(35)
for i, b in enumerate([36, 36.5, 37, 37.5, 37.75, 38, 38.25, 38.5, 38.75, 39, 39.25]): s.kick(b, .6 + .03 * i); s.clap(b, .5 + .04 * i); s.bell(65 + i, b, .45)
s.riser(39.5, 42.6, 1.1); s.silence(42.65, 42.98); s.boom(43, 1.2); s.groove(43, 6, roots=[29, 25]); s.riff(A[:12], 43, .42); s.pad([53, 56, 60, 65], 43, 52); s.boom(50, .5)
s.save('music.wav')
