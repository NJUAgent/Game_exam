// Runnable protocol example. Replace this file's strategy before submission.
let player;
function onLine(line) {
  const words = line.split(' ');
  if (words[1] === 'your_bot') player = words[2];
  if (words[0] === 'pick_starting_regions') return words.slice(2, 8).join(' ');
  if (words[0] === 'go') return 'No moves';
}
