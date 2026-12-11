package fr.polytech.learnagement;

import java.nio.charset.StandardCharsets;
import java.util.Base64;
import java.util.List;
import java.util.Map;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RestController;

/**
 * Exemple complet : contrôleur Spring Boot décodant `X-Project-Token`.
 */
@RestController
public class AbsencesController {

    @GetMapping("/")
    public Map<String, Object> index(
            @RequestHeader(value = "X-Project-Token", defaultValue = "") String token) {
        String payload = decodePayload(token);
        return Map.of("service", "learnagement-spring-boot", "tokenPresent", !payload.isEmpty());
    }

    @GetMapping("/etudiants/{idEtudiant}/absences")
    public List<Map<String, String>> absences(@PathVariable int idEtudiant) {
        return List.of(Map.of("code_module", "INFO301", "student_id", String.valueOf(idEtudiant)));
    }

    private static String decodePayload(String token) {
        String[] parts = token.split("\\.");
        if (parts.length != 3) {
            return "";
        }
        try {
            byte[] decoded = Base64.getUrlDecoder().decode(parts[1]);
            return new String(decoded, StandardCharsets.UTF_8);
        } catch (IllegalArgumentException e) {
            return "";
        }
    }
}
