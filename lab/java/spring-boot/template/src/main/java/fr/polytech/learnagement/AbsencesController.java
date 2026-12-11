package fr.polytech.learnagement;

import java.util.Map;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class AbsencesController {
    @GetMapping("/")
    public Map<String, String> health() {
        return Map.of("status", "ok");
    }
}
