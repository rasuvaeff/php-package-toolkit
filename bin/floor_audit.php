<?php

// Does a direct runtime requirement allow a version that has a security
// advisory as the lowest one of any of its `||` branches? Composer refuses to
// install such a version, so `Prefer lowest` never tests the declared floor.
//
// Runs inside the composer:2 image: composer/semver comes from composer.phar.
// Usage: php floor_audit.php <composer.json>
// Output: `FINDING: …` lines, then `DONE`; `UNCHECKED: …` and exit 2 when
// Packagist cannot be read.

declare(strict_types=1);

copy('/usr/bin/composer', '/tmp/composer.phar');
require 'phar:///tmp/composer.phar/vendor/autoload.php';

use Composer\Semver\Semver;
use Composer\Semver\VersionParser;

function fetch(string $url): ?array
{
    $context = stream_context_create(['http' => [
        'timeout' => 20,
        'ignore_errors' => true,
        'header' => 'User-Agent: floor-audit',
    ]]);

    for ($attempt = 0; $attempt < 3; ++$attempt) {
        $stream = @fopen($url, 'r', false, $context);
        $body = $stream === false ? false : stream_get_contents($stream);
        $status = $stream === false
            ? 0
            : (int) (explode(' ', stream_get_meta_data($stream)['wrapper_data'][0] ?? '')[1] ?? 0);

        if ($status === 404) {
            return null;
        }

        if ($body !== false && $status === 200 && is_array($data = json_decode($body, true))) {
            return $data;
        }

        sleep(1);
    }

    echo "UNCHECKED: cannot read {$url}\n";
    exit(2);
}

$manifest = json_decode((string) file_get_contents($argv[1]), true, flags: JSON_THROW_ON_ERROR);
$require = array_filter(
    $manifest['require'] ?? [],
    static fn(string $name): bool => str_contains($name, '/'),
    ARRAY_FILTER_USE_KEY,
);

if ($require === []) {
    echo "DONE\n";
    exit(0);
}

$response = fetch('https://packagist.org/api/security-advisories/?' . http_build_query(['packages' => array_keys($require)]));

if (!isset($response['advisories'])) {
    echo "UNCHECKED: unexpected advisories response\n";
    exit(2);
}

foreach ($response['advisories'] as $name => $advisories) {
    $metadata = fetch("https://repo.packagist.org/p2/{$name}.json");

    if ($metadata === null) {
        echo "UNCHECKED: {$name} has advisories but no version list\n";
        exit(2);
    }

    $versions = array_values(array_filter(
        array_column($metadata['packages'][$name], 'version'),
        static fn(string $version): bool => VersionParser::parseStability($version) === 'stable',
    ));
    $versions = Semver::sort($versions);

    $affecting = static fn(string $version): array => array_values(array_filter(
        $advisories,
        static fn(array $advisory): bool => Semver::satisfies($version, $advisory['affectedVersions']),
    ));

    foreach (preg_split('/\s*\|\|?\s*/', trim($require[$name])) as $branch) {
        $allowed = Semver::satisfiedBy($versions, $branch);

        if ($allowed === [] || ($hits = $affecting($allowed[0])) === []) {
            continue;
        }

        $fixed = null;

        foreach ($allowed as $version) {
            if ($affecting($version) === []) {
                $fixed = ltrim($version, 'v');
                break;
            }
        }

        printf(
            "FINDING: %s \"%s\": branch %s starts at %s with %d advisories; %s\n",
            $name,
            $require[$name],
            $branch,
            ltrim($allowed[0], 'v'),
            count($hits),
            $fixed === null ? 'every allowed version is affected' : "first clean version is {$fixed}",
        );
    }
}

echo "DONE\n";
