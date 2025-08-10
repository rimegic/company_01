const canvas = document.getElementById('tetris');
const context = canvas.getContext('2d');
const nextCanvas = document.getElementById('next');
const nextContext = nextCanvas.getContext('2d');
const scoreElement = document.getElementById('score');
const levelElement = document.getElementById('level');

const ROWS = 20;
const COLS = 10;
const BLOCK_SIZE = 24; // canvas.width / COLS = 240 / 10 = 24

// Set canvas dimensions based on constants
canvas.width = COLS * BLOCK_SIZE;
canvas.height = ROWS * BLOCK_SIZE;

// Scale the context to match the block size
context.scale(BLOCK_SIZE, BLOCK_SIZE);
nextContext.scale(BLOCK_SIZE, BLOCK_SIZE);


const COLORS = [
    null,
    '#FF0D72', // T
    '#0DC2FF', // O
    '#0DFF72', // L
    '#F538FF', // J
    '#FF8E0D', // I
    '#FFE138', // S
    '#3877FF', // Z
];

const PIECES = {
  'T': [
    [0, 1, 0],
    [1, 1, 1],
    [0, 0, 0]
  ],
  'O': [
    [2, 2],
    [2, 2]
  ],
  'L': [
    [0, 0, 3],
    [3, 3, 3],
    [0, 0, 0]
  ],
  'J': [
    [4, 0, 0],
    [4, 4, 4],
    [0, 0, 0]
  ],
  'I': [
    [0, 0, 0, 0],
    [5, 5, 5, 5],
    [0, 0, 0, 0],
    [0, 0, 0, 0]
  ],
  'S': [
    [0, 6, 6],
    [6, 6, 0],
    [0, 0, 0]
  ],
  'Z': [
    [7, 7, 0],
    [0, 7, 7],
    [0, 0, 0]
  ]
};


const board = Array.from({ length: ROWS }, () => Array(COLS).fill(0));

const player = {
    pos: {x: 0, y: 0},
    matrix: null,
    nextMatrix: null,
    score: 0,
    level: 0,
    lines: 0,
};

let pieceBag = [];

function fillPieceBag() {
    const pieces = 'TJLOISZ';
    // A simple shuffle algorithm
    pieceBag = pieces.split('').sort(() => Math.random() - 0.5);
}

function getNextPiece() {
    if (pieceBag.length === 0) {
        fillPieceBag();
    }
    const pieceType = pieceBag.pop();
    return PIECES[pieceType];
}

function playerReset() {
    player.matrix = player.nextMatrix || getNextPiece();
    player.nextMatrix = getNextPiece();

    player.pos.y = 0;
    player.pos.x = (COLS / 2 | 0) - (player.matrix[0].length / 2 | 0);

    if (collide(board, player)) {
        gameOver();
        return;
    }
}

function gameOver() {
    cancelAnimationFrame(animationFrameId);
    context.fillStyle = 'rgba(0, 0, 0, 0.75)';
    context.fillRect(0, 0, canvas.width, canvas.height);

    context.font = '1.5px sans-serif';
    context.fillStyle = 'white';
    context.textAlign = 'center';
    context.textBaseline = 'middle';
    context.fillText('게임 오버', COLS / 2, ROWS / 2 - 1);

    context.font = '0.8px sans-serif';
    context.fillText('다시 시작하려면 아무 키나 누르세요', COLS / 2, ROWS / 2 + 1);

    document.addEventListener('keydown', function onRestart() {
        document.removeEventListener('keydown', onRestart);

        board.forEach(row => row.fill(0));
        player.score = 0;
        player.lines = 0;
        player.level = 0;
        dropInterval = 1000;
        updateUI();
        fillPieceBag();
        player.nextMatrix = null;

        playerReset();
        gameLoop();
    }, { once: true });
}

function collide(board, player) {
    const [m, o] = [player.matrix, player.pos];
    for (let y = 0; y < m.length; ++y) {
        for (let x = 0; x < m[y].length; ++x) {
            if (m[y][x] !== 0 &&
               (board[y + o.y] &&
                board[y + o.y][x + o.x]) !== 0) {
                return true;
            }
        }
    }
    return false;
}

function merge(board, player) {
    player.matrix.forEach((row, y) => {
        row.forEach((value, x) => {
            if (value !== 0) {
                board[y + player.pos.y][x + player.pos.x] = value;
            }
        });
    });
}

function hardDrop() {
    while (!collide(board, player)) {
        player.pos.y++;
    }
    player.pos.y--; // Back up one step to the last valid position
    merge(board, player);
    boardSweep();
    playerReset();
    draw(); // Draw the new state immediately
}

function boardSweep() {
    let clearedLines = 0;
    outer: for (let y = board.length - 1; y > 0; --y) {
        for (let x = 0; x < board[y].length; ++x) {
            if (board[y][x] === 0) {
                continue outer;
            }
        }

        const row = board.splice(y, 1)[0].fill(0);
        board.unshift(row);
        ++y;

        clearedLines++;
    }

    if (clearedLines > 0) {
        // Score calculation
        if (clearedLines === 1) {
            player.score += 40 * (player.level + 1);
        } else if (clearedLines === 2) {
            player.score += 100 * (player.level + 1);
        } else if (clearedLines === 3) {
            player.score += 300 * (player.level + 1);
        } else if (clearedLines >= 4) {
            player.score += 1200 * (player.level + 1);
        }

        // Leveling up
        player.lines += clearedLines;
        if (player.lines > (player.level + 1) * 10) {
            player.level++;
            dropInterval = Math.max(100, 1000 - player.level * 50);
        }

        updateUI();
    }
}

function playerDrop() {
    player.pos.y++;
    if (collide(board, player)) {
        player.pos.y--;
        merge(board, player);
        boardSweep();
        playerReset();
    }
    dropCounter = 0;
}

function playerMove(dir) {
    player.pos.x += dir;
    if (collide(board, player)) {
        player.pos.x -= dir;
    }
}

function rotate(matrix, dir) {
    for (let y = 0; y < matrix.length; ++y) {
        for (let x = 0; x < y; ++x) {
            [
                matrix[x][y],
                matrix[y][x],
            ] = [
                matrix[y][x],
                matrix[x][y],
            ];
        }
    }

    if (dir > 0) {
        matrix.forEach(row => row.reverse());
    } else {
        matrix.reverse();
    }
}

function playerRotate(dir) {
    const pos = player.pos.x;
    let offset = 1;
    rotate(player.matrix, dir);
    while (collide(board, player)) {
        player.pos.x += offset;
        offset = -(offset + (offset > 0 ? 1 : -1));
        if (offset > player.matrix[0].length) {
            rotate(player.matrix, -dir);
            player.pos.x = pos;
            return;
        }
    }
}

function draw() {
    context.fillStyle = '#000';
    context.fillRect(0, 0, canvas.width, canvas.height);

    drawMatrix(board, {x: 0, y: 0}, context);
    if (player.matrix) {
        drawMatrix(player.matrix, player.pos, context);
    }
    drawNextPiece();
}

function drawNextPiece() {
    nextContext.fillStyle = '#000';
    nextContext.fillRect(0, 0, nextCanvas.width, nextCanvas.height);
    if (player.nextMatrix) {
        const matrix = player.nextMatrix;
        const canvasUnitsX = nextCanvas.width / BLOCK_SIZE;
        const canvasUnitsY = nextCanvas.height / BLOCK_SIZE;
        const offsetX = (canvasUnitsX - matrix[0].length) / 2;
        const offsetY = (canvasUnitsY - matrix.length) / 2;
        drawMatrix(player.nextMatrix, {x: offsetX, y: offsetY}, nextContext);
    }
}

function drawMatrix(matrix, offset, drawContext) {
    matrix.forEach((row, y) => {
        row.forEach((value, x) => {
            if (value !== 0) {
                drawContext.fillStyle = COLORS[value];
                drawContext.fillRect(x + offset.x,
                                 y + offset.y,
                                 1, 1);
            }
        });
    });
}

function updateUI() {
    scoreElement.innerText = player.score;
    levelElement.innerText = player.level;
}

document.addEventListener('keydown', event => {
    if (event.key === 'ArrowLeft') {
        playerMove(-1);
    } else if (event.key === 'ArrowRight') {
        playerMove(1);
    } else if (event.key === 'ArrowDown') {
        playerDrop();
    } else if (event.key === 'q' || event.key === 'ArrowUp') {
        playerRotate(-1);
    } else if (event.key === 'w') {
        playerRotate(1);
    } else if (event.code === 'Space') {
        event.preventDefault(); // Prevent page scrolling
        hardDrop();
    }
});


let dropCounter = 0;
let dropInterval = 1000; // 1 second
let lastTime = 0;
let animationFrameId;

function gameLoop(time = 0) {
    const deltaTime = time - lastTime;
    lastTime = time;

    dropCounter += deltaTime;
    if (dropCounter > dropInterval) {
        playerDrop();
    }

    draw();
    animationFrameId = requestAnimationFrame(gameLoop);
}

fillPieceBag();
playerReset();
updateUI();
gameLoop();
