-- Usuario de MySQL para la API, con privilegios mínimos.
-- Ejecute este archivo como administrador (root) después de sql/esquema.sql.
--
-- Antes de ejecutarlo, sustituya REEMPLAZAR por una contraseña propia y escriba la misma
-- en DB_CLAVE del archivo .env. La API se niega a iniciar con el valor de ejemplo.
--
-- El usuario solo puede leer, insertar y actualizar filas de estacion_met.
-- No puede borrar filas ni crear o modificar tablas.

CREATE USER IF NOT EXISTS 'estacion_api'@'localhost' IDENTIFIED BY 'REEMPLAZAR';
GRANT SELECT, INSERT, UPDATE ON estacion_met.* TO 'estacion_api'@'localhost';

-- Si el usuario ya existía y quiere cambiar su contraseña:
-- ALTER USER 'estacion_api'@'localhost' IDENTIFIED BY 'otra-contraseña';
