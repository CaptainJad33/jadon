<?php
declare(strict_types=1);

/**
 * Jadon -> Home Assistant read-only endpoint.
 * Install this file as /api/homeassistant.php on jadon.fr.
 * Set JADON_HA_API_TOKEN in the PHP/server environment.
 * Never commit the real token to Git.
 */
require_once __DIR__ . '/../lib/db.php';
require_once __DIR__ . '/../lib/presence.php';

header('Content-Type: application/json; charset=utf-8');
header('Cache-Control: no-store, private');
header('X-Content-Type-Options: nosniff');

if (($_SERVER['REQUEST_METHOD'] ?? '') !== 'GET') {
    http_response_code(405);
    header('Allow: GET');
    echo json_encode(['ok' => false, 'error' => 'method_not_allowed']);
    exit;
}

$expectedToken = (string)(getenv('JADON_HA_API_TOKEN') ?: '');
$authHeader = (string)($_SERVER['HTTP_AUTHORIZATION'] ?? '');
if ($authHeader === '' && function_exists('getallheaders')) {
    $headers = getallheaders();
    $authHeader = (string)($headers['Authorization'] ?? $headers['authorization'] ?? '');
}
$providedToken = str_starts_with($authHeader, 'Bearer ') ? trim(substr($authHeader, 7)) : '';
if ($expectedToken === '' || $providedToken === '' || !hash_equals($expectedToken, $providedToken)) {
    http_response_code(401);
    echo json_encode(['ok' => false, 'error' => 'unauthorized']);
    exit;
}

try {
    $pdo = db();
    $presenceWindowMinutes = 5;
    $onlineUsers = presence_get_online_users($presenceWindowMinutes);
    $onlineUsers = array_map(static fn(array $row): array => [
        'id' => (int)$row['id'],
        'username' => (string)$row['username'],
    ], $onlineUsers);

    $playersCount = (int)$pdo->query('SELECT COUNT(*) FROM users')->fetchColumn();
    $gamesCount = (int)$pdo->query('SELECT COUNT(*) FROM games WHERE is_visible = 1')->fetchColumn();
    $scoresCount = (int)$pdo->query('SELECT COUNT(*) FROM game_scores')->fetchColumn();

    $latestStmt = $pdo->query("SELECT gs.score, gs.player_name, gs.created_at, g.name AS game_name
        FROM game_scores gs
        INNER JOIN games g ON g.id = gs.game_id
        WHERE g.is_visible = 1
        ORDER BY gs.created_at DESC
        LIMIT 10");
    $latestScores = array_map(static fn(array $row): array => [
        'score' => (int)$row['score'],
        'player' => (string)$row['player_name'],
        'game' => (string)$row['game_name'],
        'created_at' => (string)$row['created_at'],
    ], $latestStmt->fetchAll(PDO::FETCH_ASSOC));

    $games = $pdo->query('SELECT name, slug FROM games WHERE is_visible = 1 ORDER BY name ASC')->fetchAll(PDO::FETCH_ASSOC);
    $games = array_map(static fn(array $row): array => [
        'name' => (string)$row['name'],
        'slug' => (string)$row['slug'],
    ], $games);

    echo json_encode([
        'ok' => true,
        'generated_at' => gmdate('c'),
        'presence_window_minutes' => $presenceWindowMinutes,
        'online_count' => count($onlineUsers),
        'online_users' => $onlineUsers,
        'players_count' => $playersCount,
        'games_count' => $gamesCount,
        'scores_count' => $scoresCount,
        'latest_scores' => $latestScores,
        'games' => $games,
    ], JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES);
} catch (Throwable $e) {
    error_log('Jadon Home Assistant API error: ' . $e->getMessage());
    http_response_code(500);
    echo json_encode(['ok' => false, 'error' => 'internal_error']);
}
