CREATE DATABASE scraping_tozii;
USE scraping_tozii;

CREATE TABLE imovel (
    id INT AUTO_INCREMENT PRIMARY KEY,
    codigo VARCHAR(50) UNIQUE,
    descricao TEXT,
    valor DECIMAL(16,2),

    tipo VARCHAR(50), -- tipo (casa, apartamento, kitnet, barracÃ£o..)
    modalidade VARCHAR(50), -- modalidade (aluguel/venda)
    
    bairro VARCHAR(100),
    
    area_privativa DECIMAL(10,2),
    area_total DECIMAL(10,2),
    area_construida DECIMAL(10,2),

    quantidade_quartos INT,
    quantidade_suites INT,
    quantidade_banheiros INT,
    quantidade_vagas INT
);

SELECT id, codigo, descricao, valor, tipo, modalidade, bairro, area_privativa, area_total, area_construida, 
quantidade_quartos, quantidade_suites, quantidade_banheiros, quantidade_vagas FROM imovel;

SELECT COUNT(*) FROM imovel;
