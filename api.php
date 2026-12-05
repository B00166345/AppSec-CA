<?php
// Optional explicit API front controller, useful with PHP's built-in server.
$_GET['api'] = trim((string)($_SERVER['PATH_INFO'] ?? ''), '/');
require __DIR__ . '/index.php';
