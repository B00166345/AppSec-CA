<?php
// This form receives a cart action, so this endpoint itself can stay simple.
if ($_SERVER['REQUEST_METHOD'] !== 'POST') { header('Location: ?page=cart'); exit; }
require __DIR__ . '/src/app.php';
