<?php

declare(strict_types=1);

use KLobanov\CycleOrm\Command\Database\ListCommand as DatabaseListCommand;
use KLobanov\CycleOrm\Command\Database\TableCommand as DatabaseTableCommand;
use KLobanov\CycleOrm\Command\Migrate\GenerateCommand as MigrateGenerateCommand;
use KLobanov\CycleOrm\Command\Migrate\InitCommand as MigrateInitCommand;
use KLobanov\CycleOrm\Command\Migrate\MigrateCommand;
use KLobanov\CycleOrm\Command\Migrate\ReplayCommand as MigrateReplayCommand;
use KLobanov\CycleOrm\Command\Migrate\RollbackCommand as MigrateRollbackCommand;
use KLobanov\CycleOrm\Command\Migrate\StatusCommand as MigrateStatusCommand;
use KLobanov\CycleOrm\Command\RenderCommand;
use KLobanov\CycleOrm\Command\SchemaDumpCommand;
use KLobanov\CycleOrm\Command\SyncCommand;

return [
    SyncCommand::class,
    SchemaDumpCommand::class,
    RenderCommand::class,
    DatabaseListCommand::class,
    DatabaseTableCommand::class,
    MigrateInitCommand::class,
    MigrateCommand::class,
    MigrateStatusCommand::class,
    MigrateRollbackCommand::class,
    MigrateReplayCommand::class,
    MigrateGenerateCommand::class,
];
