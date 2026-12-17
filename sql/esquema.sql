-- Base de datos y tablas de la estación meteorológica (MySQL 8.4).
-- Ejecute este archivo como administrador (root), por ejemplo desde MySQL Workbench.
-- Todas las fechas se guardan en UTC.

CREATE DATABASE IF NOT EXISTS estacion_met
  CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
USE estacion_met;

-- Cada fila es una placa o nodo IoT que puede autenticarse.
CREATE TABLE IF NOT EXISTS sensores (
  id          INT UNSIGNED NOT NULL AUTO_INCREMENT,
  sensor_id   VARCHAR(50)  NOT NULL,
  clave_hash  VARCHAR(255) NOT NULL,                       -- Argon2 ($argon2id$...), nunca la clave
  activo      BOOLEAN      NOT NULL DEFAULT TRUE,
  permisos    SET('lecturas:crear','lecturas:leer','lecturas:actualizar') NOT NULL DEFAULT '',
  created_at  DATETIME     NOT NULL DEFAULT (UTC_TIMESTAMP()),
  PRIMARY KEY (id),
  CONSTRAINT uq_sensores_sensor_id UNIQUE (sensor_id)
) ENGINE=InnoDB;

-- Cada medición es una fila nueva. updated_at queda en NULL hasta la primera corrección.
CREATE TABLE IF NOT EXISTS datos_sensores (
  id          BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  sensor_id   VARCHAR(50) NOT NULL,
  temp        DOUBLE      NOT NULL,
  humedad     DOUBLE      NOT NULL,
  created_at  DATETIME    NOT NULL DEFAULT (UTC_TIMESTAMP()),
  updated_at  DATETIME    NULL,
  PRIMARY KEY (id),
  KEY ix_datos_sensores_sensor_fecha (sensor_id, created_at),
  CONSTRAINT fk_datos_sensores_sensor FOREIGN KEY (sensor_id)
    REFERENCES sensores (sensor_id) ON UPDATE CASCADE ON DELETE RESTRICT
) ENGINE=InnoDB;
